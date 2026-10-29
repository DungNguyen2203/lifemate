import json
import tempfile
import unittest
from pathlib import Path

from training.check_leak import leaks


def write(root: Path, split: str, rows: list[dict], audio: dict[str, bytes]):
    folder = root / split
    for rel, data in audio.items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_bytes(data)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{split}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                           encoding="utf-8")


LONG = "Dạ em đã đặt lịch khám răng lúc chín giờ sáng mai cho anh rồi ạ"


class LeakTests(unittest.TestCase):  # final-image checklist §8.7 (#92)
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        write(self.root, "public_test",
              [{"id": "public_0001", "audio": "audio/p1.wav",
                "history": [{"role": "assistant", "text": LONG}, {"role": "user", "audio": "audio/p0.wav"}]}],
              {"audio/p1.wav": b"public-final", "audio/p0.wav": b"public-history"})
        write(self.root, "train", [{"id": "train_0001", "audio": "audio/t1.wav", "audio_text": "bật đèn",
                                    "history": []}], {"audio/t1.wav": b"train-only"})

    def records(self, rows):
        path = self.root / "extra.jsonl"
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return path

    def test_sentences_btc_train_already_shares_with_public_are_not_leaks(self):
        write(self.root, "train", [{"id": "train_0001", "audio": "audio/t1.wav", "audio_text": "bật đèn",
                                    "history": [{"role": "assistant", "text": LONG}]}], {"audio/t1.wav": b"train-only"})
        self.assertEqual(leaks(self.root, "public_test", [self.root / "train" / "train.jsonl"]), [])

    def test_clean_training_data_passes(self):
        self.assertEqual(leaks(self.root, "public_test", [self.root / "train" / "train.jsonl"]), [])

    def test_public_id_text_and_audio_are_caught(self):
        extra = self.records([{"id": "public_0001", "audio_text": "x", "history": []},
                              {"id": "synth_1", "audio_text": "ok", "history": [{"role": "assistant", "text": LONG}]}])
        pairs = self.root / "pairs.jsonl"
        (self.root / "copied.wav").write_bytes(b"public-history")
        pairs.write_text(json.dumps({"audio": "copied.wav", "text": "x"}) + "\n", encoding="utf-8")
        found = leaks(self.root, "public_test", [extra], [pairs])
        kinds = sorted(f["kind"] for f in found)
        self.assertEqual(kinds, ["audio", "id", "text"])


if __name__ == "__main__":
    unittest.main()
