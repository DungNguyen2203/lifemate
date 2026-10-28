import os
import unittest
from pathlib import Path

from lifemate.agent import build_request
from lifemate.contracts import Sample


class Echo:
    def __init__(self):
        self.seen = []

    def transcribe(self, audio):
        self.seen.append(audio.name)
        return f"text of {audio.stem}"


def sample(history):
    return Sample("s1", Path("audio/s1/s1.wav"), {"timezone": "Asia/Ho_Chi_Minh"}, history)


class BuildRequestHistoryTests(unittest.TestCase):
    def test_empty_history(self):
        echo = Echo()
        request = build_request(sample([]), echo)
        self.assertEqual(request.history, [])
        self.assertEqual(request.text, "text of s1")
        self.assertEqual(echo.seen, ["s1.wav"])

    def test_multi_turn_order_and_assistant_turns_kept_verbatim(self):
        call = {"name": "contacts.search", "arguments": {"query": "Dũng"}}
        history = [
            {"role": "user", "audio": Path("audio/s1/s1_u1.wav")},
            {"role": "assistant", "text": "Bạn muốn nhắn ai?"},  # no calls, no results
            {"role": "user", "audio": Path("audio/s1/s1_u2.wav")},
            {"role": "assistant", "text": "Đã tìm.", "tool_calls": [call]},  # calls without results
            {"role": "user", "audio": Path("audio/s1/s1_u3.wav")},
            {"role": "assistant", "text": "Xong.", "tool_calls": [call], "tool_results": [{"ok": True}]},
        ]
        echo = Echo()
        request = build_request(sample(history), echo)
        self.assertEqual(echo.seen, ["s1_u1.wav", "s1_u2.wav", "s1_u3.wav", "s1.wav"])
        self.assertEqual([t.get("text") for t in request.history],
                         ["text of s1_u1", "Bạn muốn nhắn ai?", "text of s1_u2", "Đã tìm.",
                          "text of s1_u3", "Xong."])
        self.assertEqual(request.history[1], history[1])
        self.assertNotIn("tool_results", request.history[3])
        self.assertEqual(request.history[5]["tool_results"], [{"ok": True}])
        self.assertTrue(all("audio" not in t for t in request.history))

    def test_request_is_a_copy(self):
        history = [{"role": "assistant", "text": "x", "tool_calls": [{"name": "a.b", "arguments": {}}]}]
        request = build_request(sample(history), Echo())
        request.history[0]["tool_calls"][0]["arguments"]["leak"] = 1
        self.assertEqual(history[0]["tool_calls"][0]["arguments"], {})


@unittest.skipUnless(os.environ.get("LIFEMATE_DATA_ROOT") and os.environ.get("LIFEMATE_HISTORY_SMOKE_ID"),
                     "opt-in real-model smoke")
class RealHistorySmoke(unittest.TestCase):
    def test_real_asr_history_request(self):
        from lifemate.asr import OfflineTranscriber
        from lifemate.data import Dataset

        root = Path(os.environ["LIFEMATE_DATA_ROOT"])
        wanted = os.environ["LIFEMATE_HISTORY_SMOKE_ID"]
        item = next(s for s in Dataset(root, "train").load_samples() if s.id == wanted)
        config = Path(__file__).resolve().parents[1] / "configs" / "asr-model.example.json"
        request = build_request(item, OfflineTranscriber.from_config(config))
        users = [t for t in request.history if t["role"] == "user"]
        self.assertEqual(len(users), sum(t["role"] == "user" for t in item.history))
        self.assertTrue(request.text.strip() and all(t["text"].strip() for t in users))


if __name__ == "__main__":
    unittest.main()
