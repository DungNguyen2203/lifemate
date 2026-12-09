import unittest

from training.asr_probe import candidates, pick, summarize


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

    def test_candidates_dedupe_and_vote_then_pick(self):
        rows = [{"id": "a", "config": "b5", "hyps": ["Cưa anh Lâm", "cưa anh lâm"]},
                {"id": "a", "config": "s09", "hyps": ["gửi anh Long"]},
                {"id": "a", "config": "s11", "hyps": ["gửi anh Long."]}]
        cs = candidates(rows)["a"]
        self.assertEqual([(c["hyp"], c["vote"]) for c in cs], [("Cưa anh Lâm", 1), ("gửi anh Long", 2)])
        cs[0].update(w=-1.0, q=-9.0)
        cs[1].update(w=-2.0, q=-3.0)
        self.assertEqual(pick(cs, 0, 0), "Cưa anh Lâm")  # Whisper alone keeps the b5 1-best
        self.assertEqual(pick(cs, 0.5, 0), "gửi anh Long")  # the LM prior flips it
        self.assertEqual(pick(cs, 0, 2), "gửi anh Long")  # so does agreement across decodes


if __name__ == "__main__":
    unittest.main()
