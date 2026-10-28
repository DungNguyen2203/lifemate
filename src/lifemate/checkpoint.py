"""Append-only run journal. Resume never re-opens a sample whose environment may have been created."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

TERMINAL = ("ok", "timeout", "error")


def fingerprint(parts: dict) -> str:
    """Hash of everything that must be identical for two journals to be merged (models, SDK, split, config)."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def sdk_digest(sdk_dir: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(Path(sdk_dir).rglob("*.py")):
        digest.update(path.relative_to(sdk_dir).as_posix().encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


class Journal:
    """Lines: header {fingerprint}, then {"id", "event": "started"} and {"id", "event": <terminal>, ...}.

    "started" is written (and fsynced) before the sample's environment can exist. A sample that
    is started but has no terminal line is `lost`: its trajectory may have executed, so it is
    reported, never retried.
    """

    def __init__(self, path: Path, fp: str, *, resume: bool):
        self.path = Path(path)
        self.done: dict[str, dict] = {}
        self.lost: set[str] = set()
        if self.path.exists():
            if not resume:
                raise FileExistsError(f"{self.path} exists; pass resume to continue it")
            lines = [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines() if x.strip()]
            if not lines or lines[0].get("fingerprint") != fp:
                raise ValueError("journal fingerprint mismatch: models/SDK/split/config differ")
            started = set()
            for line in lines[1:]:
                if line["event"] == "started":
                    started.add(line["id"])
                elif line["event"] in TERMINAL:
                    self.done[line["id"]] = line
            self.lost = started - set(self.done)
        elif resume:
            raise FileNotFoundError(f"nothing to resume at {self.path}")
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._append({"fingerprint": fp}, mode="x")

    def _append(self, record: dict, mode: str = "a") -> None:
        with self.path.open(mode, encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    def should_run(self, sample_id: str) -> bool:
        return sample_id not in self.done and sample_id not in self.lost

    def start(self, sample_id: str) -> None:
        if not self.should_run(sample_id):
            raise RuntimeError(f"{sample_id} already started in this run; not re-opened")
        self.lost.add(sample_id)  # until finished, a crash leaves it lost
        self._append({"id": sample_id, "event": "started"})

    def finish(self, result: dict) -> None:
        record = {**result, "event": result["status"]}
        self._append(record)
        self.lost.discard(result["id"])
        self.done[result["id"]] = record
