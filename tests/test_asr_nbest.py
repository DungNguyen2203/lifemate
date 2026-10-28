import unittest

from lifemate.text_normalize import format_nbest


class NBestTests(unittest.TestCase):
    def test_single_or_identical_hypotheses_give_plain_text(self):
        self.assertEqual(format_nbest(["Gọi cho Lan"]), "Gọi cho Lan")
        self.assertEqual(format_nbest(["Gọi cho Lan.", "gọi cho lan", "  "]), "Gọi cho Lan.")

    def test_distinct_alternatives_listed_after_best(self):
        text = format_nbest(["Mở cho Lan", "Gọi cho Lan", "Mở cho Lan nhé", "Gọi cho Lan."], limit=3)
        self.assertEqual(text, "Mở cho Lan\n(ASR có thể nghe thành: Gọi cho Lan | Mở cho Lan nhé)")

    def test_plain_string_passes_through(self):
        self.assertEqual(format_nbest("chào"), "chào")


if __name__ == "__main__":
    unittest.main()


class FakeGenerateTests(unittest.TestCase):
    """OfflineTranscriber.transcribe_sample with `nbest`: the final clip gets N-best text, history stays 1-best."""

    def make(self, nbest):
        from lifemate.asr import OfflineTranscriber
        t = OfflineTranscriber("repo", "0" * 40, num_beams=5, history_num_beams=1, nbest=nbest)
        t.calls = []

        def fake(clips, num_beams, prompt=None, num_return=1):
            t.calls.append((len(clips), num_beams, num_return))
            if num_return > 1:
                return [["Mở cho Lan", "Gọi cho Lan", "mở cho lan"][:num_return]]
            return ["h"] * len(clips)
        t._generate = fake
        return t

    def test_final_clip_nbest_history_single(self):
        import tempfile
        from pathlib import Path
        from tests.test_asr import write_wav
        with tempfile.TemporaryDirectory() as d:
            a, h = Path(d, "a.wav"), Path(d, "h.wav")
            write_wav(a); write_wav(h)
            t = self.make(3)
            earlier, text = t.transcribe_sample(a, [h], [], None)
        self.assertEqual(earlier, ["h"])
        self.assertEqual(text, "Mở cho Lan\n(ASR có thể nghe thành: Gọi cho Lan)")
        self.assertEqual(t.calls, [(1, 1, 1), (1, 5, 3)])

    def test_nbest_off_is_plain(self):
        import tempfile
        from pathlib import Path
        from tests.test_asr import write_wav
        with tempfile.TemporaryDirectory() as d:
            a = Path(d, "a.wav"); write_wav(a)
            t = self.make(1)
            self.assertEqual(t.transcribe_sample(a, [], [], None), ([], "h"))
