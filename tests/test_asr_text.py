import tempfile
import unittest
from pathlib import Path

from lifemate.asr import strip_prompt
from lifemate.asr_context import build_prompt
from lifemate.text_normalize import spoken_digits_to_numerals
from tests.helpers import MemoryEnvironment, catalog_fixture, make_dataset


class SpokenDigitsTests(unittest.TestCase):
    def test_runs_of_four_or_more_digit_words_become_numerals(self):
        self.assertEqual(spoken_digits_to_numerals("gọi số không chín tám bảy không không một"),
                         "gọi số 0987001")
        self.assertEqual(spoken_digits_to_numerals("số Không, chín - tám bảy nhé"), "số 0987 nhé")

    def test_grouped_reading_with_pauses_is_one_number(self):
        # invented number, read in groups with commas the way people pause
        self.assertEqual(spoken_digits_to_numerals("số không tám một, hai ba bốn, năm năm sáu bảy nhé"),
                         "số 0812345567 nhé")

    def test_short_runs_and_ordinary_words_untouched(self):
        for text in ("đặt bàn hai ba người", "thứ tư tuần sau", "một hai ba", "năm nay"):
            with self.subTest(text=text):
                self.assertEqual(spoken_digits_to_numerals(text), text)

    def test_leading_year_word_kept(self):
        self.assertEqual(spoken_digits_to_numerals("năm hai không hai sáu"), "năm 2026")
        self.assertEqual(spoken_digits_to_numerals("năm sáu bảy tám"), "5678")  # 4 words: all digits

    def test_digit_words_inside_longer_words_untouched(self):
        self.assertEqual(spoken_digits_to_numerals("hainam một hai ba bốnx"), "hainam một hai ba bốnx")


class ContextPromptTests(unittest.TestCase):
    def test_last_assistant_text_and_result_names(self):
        history = [{"role": "user", "audio": "a.wav"},
                   {"role": "assistant", "text": "Cũ", "tool_results": [{"items": [{"name": "Old"}]}]},
                   {"role": "user", "audio": "b.wav"},
                   {"role": "assistant", "text": " Bạn muốn gọi ai? ",
                    "tool_results": [{"ok": True, "contacts": [{"id": "c1", "name": "Lan Anh"},
                                                               {"id": "c2", "name": "Minh"},
                                                               {"id": "c3", "name": "Lan Anh"}]}]}]
        self.assertEqual(build_prompt(history), "Bạn muốn gọi ai? Lan Anh, Minh")

    def test_profile_names_lead_and_are_not_repeated(self):
        profile = {"name": "Demo An", "city": "Demo City", "home_address": "12 Demo St"}
        history = [{"role": "assistant", "text": "Gọi ai?", "tool_results": [{"contacts": [{"name": "Demo An"},
                                                                                         {"name": "Bình"}]}]}]
        self.assertEqual(build_prompt(history, profile), "Demo An, Demo City. Gọi ai? Bình")
        self.assertEqual(build_prompt([], profile), "Demo An, Demo City.")
        self.assertIsNone(build_prompt([], {"name": " "}))

    def test_no_assistant_turn_gives_none_and_long_prompt_keeps_tail(self):
        self.assertIsNone(build_prompt([]))
        self.assertIsNone(build_prompt([{"role": "assistant", "text": "  "}]))
        long = build_prompt([{"role": "assistant", "text": "x" * 1000 + "END"}])
        self.assertEqual(len(long), 400)
        self.assertTrue(long.endswith("END"))

    def test_strip_prompt(self):
        self.assertEqual(strip_prompt(" Bạn muốn gọi ai? gọi Lan ", "Bạn muốn gọi ai?"), "gọi Lan")
        self.assertEqual(strip_prompt(" gọi Lan ", None), "gọi Lan")


class WholeSampleTranscriber:
    def __init__(self):
        self.calls = []

    def transcribe_sample(self, audio, history_audio, history, profile=None):
        self.calls.append(([a.name for a in history_audio], audio.name, history, profile))
        return [f"h:{a.name}" for a in history_audio], "turn on lamp"


class BatchedRequestTests(unittest.TestCase):
    def setUp(self):
        from lifemate.data import Dataset
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        make_dataset(Path(self.tmp.name))
        self.sample = Dataset(Path(self.tmp.name), "train").load_samples()[0]

    def test_one_call_per_sample_with_assistant_context_only(self):
        from lifemate.agent import build_request
        transcriber = WholeSampleTranscriber()
        request = build_request(self.sample, transcriber)
        (history_names, final, context, profile), = transcriber.calls
        self.assertEqual((history_names, final), (["earlier.wav"], "latest.wav"))
        self.assertEqual(profile["name"], "Demo")
        self.assertEqual([t["role"] for t in context], ["assistant"])
        self.assertNotIn("SECRET", repr(context))
        self.assertEqual(request.text, "turn on lamp")
        self.assertEqual(request.history[0], {"role": "user", "text": "h:earlier.wav"})
        self.assertEqual(request.history[1]["role"], "assistant")

    def test_wrong_history_count_rejected(self):
        from lifemate.agent import build_request

        class Short(WholeSampleTranscriber):
            def transcribe_sample(self, audio, history_audio, history, profile=None):
                return [], "x"

        with self.assertRaisesRegex(ValueError, "history transcripts"):
            build_request(self.sample, Short())

    def test_recorder_times_whole_sample_transcription(self):
        from lifemate.inference import InferenceConfig, infer_one

        class Stop:
            def next_call(self, request, tools, observations):
                return None

        result = infer_one(self.sample, catalog_fixture(), WholeSampleTranscriber(), Stop(),
                           lambda sid: MemoryEnvironment(), InferenceConfig())
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["trace"]["request_text"], "turn on lamp")
        self.assertEqual(result["trace"]["events"], [])


if __name__ == "__main__":
    unittest.main()
