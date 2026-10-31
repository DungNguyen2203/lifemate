import tempfile
import unittest
from pathlib import Path

from tests.helpers import MemoryEnvironment, catalog_fixture, make_dataset, record_fixture
from training.rl_rollout import TextTranscriber, group_advantages, prefix_progress, rollout


class ScriptedLLM:
    """Returns fixed turns and records them as (prompt, completion) pairs like SamplingLLM."""

    def __init__(self, texts):
        self.texts, self.turns = list(texts), []

    def generate(self, messages, chat_tools):
        text = self.texts.pop(0)
        self.turns.append((str(len(messages)), text))
        return text


CALL = '<tool_call>\n{"name": "lamp.set", "arguments": {"id": "invented_lamp"}}\n</tool_call>'


class RolloutTests(unittest.TestCase):
    def setUp(self):
        from lifemate.data import Dataset
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        row = record_fixture()
        row["label"] = {"tool_calls": [{"name": "lamp.set", "arguments": {"id": "invented_lamp"}}],
                        "tool_results": [{"ok": True}], "final_state": {}}
        make_dataset(Path(self.tmp.name), rows=[row])
        self.dataset = Dataset(Path(self.tmp.name), "train")
        self.sample = self.dataset.load_samples()[0]
        self.gold = row["label"]["tool_calls"]
        env = MemoryEnvironment(); env.call("lamp.set", {"id": "invented_lamp"})
        self.gold_hash = env.get_state_hash()
        self.envs = []

    def factory(self, sample_id):  # decision #25: a fresh env per rollout, training only
        self.envs.append(MemoryEnvironment())
        return self.envs[-1]

    def play(self, texts):
        llm = ScriptedLLM(texts)
        transcriber = TextTranscriber({"audio/invented_1/latest.wav": "bật đèn"}, self.dataset.folder,
                                      fallback={"audio/invented_1/earlier.wav": "chào"})
        reward = rollout(self.sample, catalog_fixture(), llm, transcriber, self.factory,
                         self.gold, self.gold_hash)
        return reward, llm.turns

    def test_correct_trajectory_scores_one_and_records_turns(self):
        (reward, progress), turns = self.play([CALL, "Đã xong."])
        self.assertEqual((reward, progress), (1.0, 1.0))
        self.assertEqual(len(turns), 2)
        self.assertEqual(len(self.envs), 1)

    def test_wrong_or_broken_trajectory_scores_zero(self):
        self.assertEqual(self.play(["Đã xong."])[0], (0.0, 0.0))
        result, _ = self.play(["<tool_call>{bad", "<tool_call>{bad"])  # retry once, then error
        self.assertEqual(result, (0.0, 0.0))

    def test_transcriber_uses_asr_text_then_fallback(self):
        t = TextTranscriber({"audio/a.wav": "asr"}, Path("/d"), fallback={"audio/b.wav": "gold"})
        self.assertEqual((t.transcribe(Path("/d/audio/a.wav")), t.transcribe(Path("/d/audio/b.wav"))), ("asr", "gold"))
        nbest = TextTranscriber({"audio/a.wav": ["mo", "goi"]}, Path("/d"), fallback={})
        self.assertIn("goi", nbest.transcribe(Path("/d/audio/a.wav")))

    def test_prefix_progress_counts_leading_gold_calls_in_order(self):
        a = {"name": "x.a", "arguments": {"id": 1}}
        b = {"name": "x.b", "arguments": {}}
        c = {"name": "x.c", "arguments": {}}
        self.assertEqual(prefix_progress([a, b, c], [a, b, {"name": "x.z", "arguments": {}}], {}), 2 / 3)
        self.assertEqual(prefix_progress([a, b], [b, a], {}), 0.0)
        self.assertEqual(prefix_progress([], [], {}), 1.0)
        self.assertEqual(prefix_progress([], [a], {}), 0.0)

    def test_group_advantages(self):
        self.assertEqual(group_advantages([1.0, 1.0, 1.0]), [0.0, 0.0, 0.0])
        adv = group_advantages([1.0, 0.0])
        self.assertAlmostEqual(adv[0], 1.0, places=3)
        self.assertAlmostEqual(adv[1], -1.0, places=3)


class RetiredTests(unittest.TestCase):  # 2910 §8.9
    def test_train_rl_refuses_to_run(self):
        from training.train_rl import main
        with self.assertRaises(SystemExit) as stop:
            main(["--data-root", "x", "--split-file", "y"])
        self.assertIn("retired", str(stop.exception.code))


if __name__ == "__main__":
    unittest.main()
