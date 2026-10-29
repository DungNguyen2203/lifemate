"""Hard deadline: models live in a child process; the parent owns the ToolEnv and the loop.

At the deadline the parent kills the child (a hung model cannot be interrupted in-process),
so the sample's real SDK log/hash survive in the parent. A timed-out sample is never re-run: the
batch records it and moves on.

P30: the child reports "ready" once its models are loaded. `warm()` waits for that with no
deadline, so the batch loads (and, after a kill, reloads) models before the next sample's clock
starts. Without a warm-up, loading is counted against the first sample, as before.
"""
from __future__ import annotations

import multiprocessing
import time
import traceback


class WorkerError(RuntimeError):
    """The model raised inside the worker; message carries the original type and text."""


def deterministic_runtime() -> None:
    """Baseline v2 R2: same output on every run. The cuBLAS workspace must be set before CUDA starts;
    TF32 off; deterministic kernels where torch has them (warn, not fail, where it does not)."""
    import os
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    try:
        import torch
    except ImportError:  # CPU-only test environments without torch
        return
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.use_deterministic_algorithms(True, warn_only=True)


def _serve(conn, build) -> None:
    deterministic_runtime()
    components = build()  # e.g. {"transcriber": OfflineTranscriber, "planner": OfflinePlanner}
    conn.send(("ready", None))
    while True:
        message = conn.recv()
        if message is None:
            return
        component, method, args = message
        try:
            conn.send(("ok", getattr(components[component], method)(*args)))
        except Exception as exc:  # report, keep serving
            conn.send(("error", f"{type(exc).__name__}: {exc}", traceback.format_exc(limit=3)))


class ModelWorker:
    """`build` must be a picklable top-level callable returning the component dict."""

    def __init__(self, build, *, clock=time.monotonic):
        self.build, self.clock = build, clock
        self.deadline: float | None = None
        self.starts = 0
        self._process = self._conn = None
        self._ready = False

    def _start(self) -> None:
        parent, child = multiprocessing.Pipe()
        self._process = multiprocessing.get_context("spawn").Process(
            target=_serve, args=(child, self.build), daemon=True)
        self._process.start()
        self._conn = parent
        self._ready = False
        self.starts += 1

    def warm(self, timeout: float | None = None) -> None:
        """Start the child if needed and wait until its models are loaded (outside any deadline)."""
        if not self.alive:
            self._start()
        self._await_ready(timeout, "model worker did not finish loading")

    def _await_ready(self, timeout: float | None, message: str) -> None:
        if self._ready:
            return
        if not self._conn.poll(timeout):
            self.kill()
            raise TimeoutError(message)
        try:
            reply = self._conn.recv()
        except EOFError:
            self.kill()
            raise WorkerError("model worker died while loading models") from None
        if reply[0] != "ready":
            self.kill()
            raise WorkerError(f"unexpected first message from model worker: {reply[0]!r}")
        self._ready = True

    @property
    def alive(self) -> bool:
        return self._process is not None and self._process.is_alive()

    def kill(self) -> None:
        if self._process is not None:
            self._process.kill()
            self._process.join()
        self._process = self._conn = None
        self._ready = False

    def close(self) -> None:
        if self._process is not None and self._process.is_alive():
            self._conn.send(None)
            self._process.join(timeout=10)
        self.kill()

    def call(self, component: str, method: str, *args):
        if not self.alive:
            self._start()
        remaining = None if self.deadline is None else self.deadline - self.clock()
        if remaining is not None and remaining <= 0:
            raise TimeoutError("sample exceeded hard deadline")
        self._await_ready(remaining, "sample exceeded hard deadline while loading models; model worker killed")
        remaining = None if self.deadline is None else self.deadline - self.clock()
        self._conn.send((component, method, args))
        if not self._conn.poll(remaining):
            self.kill()
            raise TimeoutError("sample exceeded hard deadline; model worker killed")
        try:
            reply = self._conn.recv()
        except EOFError:
            self.kill()
            raise WorkerError("model worker died") from None
        if reply[0] == "error":
            raise WorkerError(reply[1])
        return reply[1]


class RemoteTranscriber:
    def __init__(self, worker: ModelWorker):
        self.worker = worker

    def transcribe(self, audio):
        return self.worker.call("transcriber", "transcribe", audio)

    def transcribe_sample(self, audio, history_audio, history, profile=None):
        return self.worker.call("transcriber", "transcribe_sample", audio, history_audio, history, profile)


class RemotePlanner:
    def __init__(self, worker: ModelWorker):
        self.worker = worker

    def next_call(self, request, tools, observations):
        return self.worker.call("planner", "next_call", request, tools, observations)
