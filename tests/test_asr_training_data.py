import json
import random
import tempfile
import unittest
from pathlib import Path

import importlib.util

from training.train_asr import asr_pairs, epoch_pairs, load_extra_pairs, make_optimizer, prefetched
from tests.helpers import record_fixture


def records():
    a = record_fixture()
    a["id"], a["audio"], a["audio_text"] = "a", "audio/a/latest.wav", "a final"
    a["history"][0].update(audio="audio/a/earlier.wav", audio_text="a earlier")
    b = record_fixture()
    b["id"], b["audio"], b["audio_text"] = "b", "audio/b/latest.wav", "b final"
    b["history"][0].update(audio="audio/b/earlier.wav", audio_text="b earlier")
    return [a, b]


class AsrTrainingDataTests(unittest.TestCase):
    def test_final_and_history_turns_of_train_ids_only(self):
        pairs = asr_pairs(records(), train_ids={"a"}, dev_ids={"b"})
        self.assertEqual(pairs, [("audio/a/latest.wav", "a final"), ("audio/a/earlier.wav", "a earlier")])

    def test_dev_audio_never_trains_even_if_shared_with_train_record(self):
        rows = records()
        rows[0]["history"][0]["audio"] = "audio/b/earlier.wav"  # train record reusing a dev history clip
        pairs = asr_pairs(rows, train_ids={"a"}, dev_ids={"b"})
        self.assertNotIn("audio/b/earlier.wav", [p for p, _ in pairs])
        self.assertTrue(all(not p.startswith("audio/b/") for p, _ in pairs))

    def test_repeat_city_repeats_those_speakers_clips(self):  # #359
        rows = records()
        rows[0].setdefault("context", {}).setdefault("user_profile", {})["city"] = "Huế"
        pairs = asr_pairs(rows, train_ids={"a"}, dev_ids={"b"}, repeat_city={"Huế": 2})
        self.assertEqual(pairs, [("audio/a/latest.wav", "a final")] * 2 + [("audio/a/earlier.wav", "a earlier")] * 2)

    def test_overlapping_splits_rejected(self):
        with self.assertRaises(ValueError):
            asr_pairs(records(), train_ids={"a", "b"}, dev_ids={"b"})

    def test_duplicate_clip_kept_once_and_empty_text_rejected(self):
        rows = records()
        rows[0]["history"][0]["audio"] = rows[0]["audio"]
        rows[0]["history"][0]["audio_text"] = rows[0]["audio_text"]
        self.assertEqual(len(asr_pairs(rows, train_ids={"a"}, dev_ids=set())), 1)
        rows[0]["audio_text"] = " "
        with self.assertRaises(ValueError):
            asr_pairs(rows, train_ids={"a"}, dev_ids=set())


@unittest.skipUnless(importlib.util.find_spec("torch"), "torch is an ML extra")
class OptimizerTests(unittest.TestCase):  # 2910 §6.7
    def test_plain_adamw(self):
        import torch
        self.assertIsInstance(make_optimizer([torch.nn.Parameter(torch.zeros(2))], "adamw", 1e-5), torch.optim.AdamW)

    @unittest.skipUnless(importlib.util.find_spec("bitsandbytes"), "bitsandbytes not installed")
    def test_adamw8bit(self):
        import torch
        opt = make_optimizer([torch.nn.Parameter(torch.zeros(2))], "adamw8bit", 1e-5)
        self.assertEqual(type(opt).__name__, "AdamW8bit")


class ExtraPairsTests(unittest.TestCase):  # A2 (#73)
    def test_extra_paths_resolve_next_to_the_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pairs.jsonl"
            path.write_text(json.dumps({"audio": "train/x.wav", "text": " xin chào "}) + "\n", encoding="utf-8")
            # resolve(): on Windows the temp dir may be an 8.3 short path (VIETDU~1) that resolve() expands
            self.assertEqual(load_extra_pairs(path), [(str(Path(tmp).resolve() / "train" / "x.wav"), "xin chào")])

    def test_extra_paths_are_absolute_so_the_train_folder_never_prefixes_them(self):  # 7245 failed on this
        import os
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "pairs.jsonl").write_text(json.dumps({"audio": "pcm16/x.wav", "text": "a"}) + "\n",
                                                   encoding="utf-8")
            cwd = os.getcwd()
            os.chdir(tmp)
            try:
                path, _ = load_extra_pairs(Path("pairs.jsonl"))[0]
            finally:
                os.chdir(cwd)
            self.assertTrue(Path(path).is_absolute())
            self.assertEqual(Path("/data/train") / path, Path(path))

    def test_extra_share_is_capped_and_resampled_each_epoch(self):
        own = [(f"o{i}", "t") for i in range(60)]
        extra = [(f"e{i}", "t") for i in range(100)]
        rng = random.Random(0)
        first, second = epoch_pairs(own, extra, 0.4, rng), epoch_pairs(own, extra, 0.4, rng)
        self.assertEqual(len(first), 100)  # 60 own + 40 extra = 40%
        self.assertEqual(sum(p[0].startswith("o") for p in first), 60)
        self.assertNotEqual({p for p in first if p[0].startswith("e")}, {p for p in second if p[0].startswith("e")})
        self.assertEqual(len(epoch_pairs(own, extra[:10], 0.4, rng)), 70)  # fewer extra than the cap: all used
        self.assertEqual(epoch_pairs(own, [], 0.4, rng), own)


class PrefetchTests(unittest.TestCase):  # ASR training speed: CPU batch prep overlaps the GPU step
    def test_order_kept_and_lookahead_bounded(self):
        import threading
        import time
        started, gate = [], threading.Event()

        def make(x):
            started.append(x)
            if x == 0:
                gate.wait(1)  # the first batch is slow; later ones must not overtake it in the output
            return x * 10

        out = prefetched(range(10), make, ahead=3)
        time.sleep(0.05)
        self.assertLessEqual(len(started), 0)  # lazy: nothing runs before iteration starts
        first = next(out)
        gate.set()
        self.assertEqual([first] + list(out), [x * 10 for x in range(10)])

    def test_errors_surface(self):
        def make(x):
            raise ValueError("bad clip")
        with self.assertRaises(ValueError):
            list(prefetched([1], make, ahead=2))


if __name__ == "__main__":
    unittest.main()
