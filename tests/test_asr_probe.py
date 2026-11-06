import unittest

from training.asr_probe import summarize


class AsrProbeTests(unittest.TestCase):  # #357
    def test_oracle_and_vote_pick_among_hypotheses(self):
        refs = {"a": "gửi anh Long", "b": "tắt đèn"}
        rows = [{"id": "a", "config": "b5", "hyps": ["cưa anh Lâm"]},
                {"id": "a", "config": "s09", "hyps": ["gửi anh Long"]},
                {"id": "a", "config": "s11", "hyps": ["gửi anh Long"]},
                {"id": "b", "config": "b5", "hyps": ["tắt đèn"]},
                {"id": "b", "config": "s09", "hyps": ["tắt đèn"]},
                {"id": "b", "config": "s11", "hyps": ["bật đèn"]},
                {"id": "c", "config": "b5", "hyps": ["chỉ một cấu hình"]}]  # incomplete clip: ignored
        r = summarize(rows, refs, lambda i, h: h != refs[i])
        self.assertEqual(r["clips"], 2)
        self.assertEqual(r["b5"], {"wer": 0.4, "entity_error": 0.5})
        self.assertEqual(r["vote"], {"wer": 0.0, "entity_error": 0.0})
        self.assertEqual(r["oracle_all"]["entity_error"], 0.0)
        self.assertEqual(r["oracle_all"]["clips_with_a_different_hypothesis"], 2)


if __name__ == "__main__":
    unittest.main()
