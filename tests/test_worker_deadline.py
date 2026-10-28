import time
import unittest
from pathlib import Path

from lifemate.contracts import ToolCall
from lifemate.worker import ModelWorker, RemotePlanner, RemoteTranscriber, WorkerError


class _Stub:
    def transcribe(self, audio):
        if audio.name == "hang.wav":
            time.sleep(60)
        if audio.name == "bad.wav":
            raise ValueError("audio is empty")
        return f"text {audio.stem}"

    def next_call(self, request, tools, observations):
        return ToolCall("lamp.set", {"n": len(observations)})


def build_stub():
    stub = _Stub()
    return {"transcriber": stub, "planner": stub}


class WorkerDeadlineTests(unittest.TestCase):
    def setUp(self):
        self.worker = ModelWorker(build_stub)
        self.addCleanup(self.worker.close)

    def test_round_trip(self):
        self.assertEqual(RemoteTranscriber(self.worker).transcribe(Path("a.wav")), "text a")
        self.assertEqual(RemotePlanner(self.worker).next_call(None, [], [1, 2]), ToolCall("lamp.set", {"n": 2}))
        self.assertEqual(self.worker.starts, 1)  # model loaded once, reused
        self.assertTrue(self.worker.alive)
        self.worker.kill()
        self.assertFalse(self.worker.alive)

    def test_hung_model_is_killed_at_deadline_then_worker_restarts(self):
        transcriber = RemoteTranscriber(self.worker)
        transcriber.transcribe(Path("warm.wav"))
        self.worker.deadline = time.monotonic() + 1.0
        start = time.monotonic()
        with self.assertRaisesRegex(TimeoutError, "killed"):
            transcriber.transcribe(Path("hang.wav"))
        self.assertLess(time.monotonic() - start, 10)
        self.worker.deadline = None
        self.assertEqual(transcriber.transcribe(Path("b.wav")), "text b")
        self.assertEqual(self.worker.starts, 2)

    def test_expired_deadline_rejected_before_sending(self):
        self.worker.deadline = time.monotonic() - 1
        with self.assertRaisesRegex(TimeoutError, "hard deadline"):
            RemoteTranscriber(self.worker).transcribe(Path("a.wav"))

    def test_model_exception_reported_and_worker_survives(self):
        transcriber = RemoteTranscriber(self.worker)
        with self.assertRaisesRegex(WorkerError, "ValueError: audio is empty"):
            transcriber.transcribe(Path("bad.wav"))
        self.assertEqual(transcriber.transcribe(Path("c.wav")), "text c")
        self.assertEqual(self.worker.starts, 1)


if __name__ == "__main__":
    unittest.main()
