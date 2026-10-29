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


def build_slow_stub():
    time.sleep(2.0)  # stands in for loading ASR + LLM weights
    return build_stub()


def build_broken():
    raise OSError("weights missing")


class _RuntimeProbe:
    def transcribe(self, audio):
        import os
        import torch
        return {"cublas": os.environ.get("CUBLAS_WORKSPACE_CONFIG"), "tf32": torch.backends.cuda.matmul.allow_tf32,
                "cudnn_tf32": torch.backends.cudnn.allow_tf32,
                "deterministic": torch.are_deterministic_algorithms_enabled()}


def build_runtime_probe():
    return {"transcriber": _RuntimeProbe(), "planner": _RuntimeProbe()}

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


class WorkerWarmUpTests(unittest.TestCase):
    def test_warm_loads_outside_the_deadline(self):
        worker = ModelWorker(build_slow_stub)
        self.addCleanup(worker.close)
        worker.warm()
        worker.deadline = time.monotonic() + 1.0  # shorter than the load; must not matter now
        self.assertEqual(RemoteTranscriber(worker).transcribe(Path("a.wav")), "text a")
        worker.warm()  # no-op when ready
        self.assertEqual(worker.starts, 1)

    def test_loading_inside_a_short_deadline_times_out_and_kills(self):
        worker = ModelWorker(build_slow_stub)
        self.addCleanup(worker.close)
        worker.deadline = time.monotonic() + 0.5
        with self.assertRaisesRegex(TimeoutError, "loading models; model worker killed"):
            RemoteTranscriber(worker).transcribe(Path("a.wav"))
        self.assertFalse(worker.alive)
        worker.deadline = None
        worker.warm()  # the batch reloads before the next sample's clock starts
        self.assertTrue(worker.alive)
        self.assertEqual(worker.starts, 2)

    def test_build_failure_reported(self):
        worker = ModelWorker(build_broken)
        self.addCleanup(worker.close)
        with self.assertRaisesRegex(WorkerError, "died while loading"):
            worker.warm(timeout=60)



class DeterministicRuntimeTests(unittest.TestCase):
    def test_worker_sets_deterministic_flags_before_models_load(self):
        try:
            import torch  # noqa: F401
        except ImportError:
            self.skipTest("torch not installed")
        worker = ModelWorker(build_runtime_probe)
        self.addCleanup(worker.close)
        self.assertEqual(RemoteTranscriber(worker).transcribe(Path("x.wav")),
                         {"cublas": ":4096:8", "tf32": False, "cudnn_tf32": False, "deterministic": True})


if __name__ == "__main__":
    unittest.main()
