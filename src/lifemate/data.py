"""Read allowed inputs only. Never walk or read *_environment directories."""
from __future__ import annotations

import copy
import json
from pathlib import Path

from .contracts import Sample

SPLITS = ("train", "public_test", "private_test")


def require_safe_path(path: Path) -> Path:
    """Reject environment paths both before and after resolving symlinks."""
    for candidate in (path.absolute(), path.resolve()):
        if any(part.lower().endswith("_environment") for part in candidate.parts):
            raise ValueError("direct access to environment paths is forbidden")
    return path.resolve()


class Dataset:
    def __init__(self, root: Path, split: str):
        if split not in SPLITS:
            raise ValueError(f"split must be one of {SPLITS}")
        self.root = require_safe_path(Path(root))
        self.split = split
        self.folder = require_safe_path(self.root / split)
        if not self.folder.is_relative_to(self.root):
            raise ValueError("split resolves outside data root")

    def _input_file(self, filename: str) -> Path:
        path = require_safe_path(self.folder / filename)
        if not path.is_relative_to(self.folder):
            raise ValueError("input resolves outside split")
        return path

    def _audio(self, relative: str) -> Path:
        if not isinstance(relative, str) or not relative:
            raise ValueError("invalid audio path")
        # Manifest paths use POSIX separators; reject alternate traversal too.
        rel = Path(relative.replace("\\", "/"))
        if rel.is_absolute() or ".." in rel.parts or not rel.parts or rel.parts[0] != "audio":
            raise ValueError("audio path must stay inside audio/")
        path = require_safe_path(self.folder / rel)
        if not path.is_relative_to(self.folder / "audio") or not path.is_file():
            raise ValueError("audio path is missing or outside audio/")
        return path

    def load_catalog(self) -> dict:
        with self._input_file(f"{self.split}_tools_catalog.json").open(encoding="utf-8") as stream:
            catalog = json.load(stream)
        if not isinstance(catalog, dict) or not isinstance(catalog.get("apps"), list):
            raise ValueError("catalog must contain apps[]")
        return catalog

    def load_samples(self) -> list[Sample]:
        """Validate all records before creating any SDK environment."""
        samples = []
        ids = set()
        with self._input_file(f"{self.split}.jsonl").open(encoding="utf-8") as stream:
            for number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    item = json.loads(line)
                    sample = self._sample(item)
                except json.JSONDecodeError:
                    raise ValueError(f"invalid JSON at line {number}") from None
                except ValueError as exc:
                    raise ValueError(f"invalid sample at line {number}: {exc}") from None
                except (TypeError, KeyError, AttributeError) as exc:
                    raise ValueError(f"invalid sample at line {number}: {type(exc).__name__}") from None
                if sample.id in ids:
                    raise ValueError(f"duplicate sample ID at line {number}")
                ids.add(sample.id)
                samples.append(sample)
        return samples

    def _sample(self, item: dict) -> Sample:
        sample_id = item["id"]
        if (not isinstance(sample_id, str) or not sample_id or sample_id in (".", "..")
                or any(c in sample_id for c in "/\\:")):
            raise ValueError("invalid sample ID")
        context = {k: copy.deepcopy(item["context"][k]) for k in (
            "current_time", "timezone", "location", "user_profile", "installed_apps")}
        if not isinstance(context["installed_apps"], dict):
            raise ValueError("installed_apps must be an object")
        if not isinstance(item["history"], list):
            raise ValueError("history must be an array")
        history = []
        for turn in item["history"]:
            if turn["role"] == "user":
                history.append({"role": "user", "audio": self._audio(turn["audio"])})
            elif turn["role"] == "assistant":
                clean = {"role": "assistant", "text": turn["text"]}
                for key in ("tool_calls", "tool_results"):
                    if key in turn:
                        clean[key] = copy.deepcopy(turn[key])
                history.append(clean)
            else:
                raise ValueError("unsupported history role")
        return Sample(sample_id, self._audio(item["audio"]), context, history)
