"""Download a pinned HF snapshot and check every file against the Hub's sizes (#65).

A download made while the Datastore was over quota left zero-length / truncated safetensors shards that
huggingface_hub still treated as complete, so the next job loaded a broken model (7459). Files whose size
differs from the Hub are fetched again; the path is printed only when every file matches.

    python training/fetch_model.py Qwen/Qwen3.5-35B-A3B-GPTQ-Int4 3af5ca29...
"""
from __future__ import annotations

import sys
from pathlib import Path


def mismatched(local: Path, expected: dict[str, int]) -> list[str]:
    return sorted(name for name, size in expected.items()
                  if not (local / name).is_file() or (local / name).stat().st_size != size)


def main(argv=None) -> int:
    from huggingface_hub import HfApi, hf_hub_download, snapshot_download

    repo, revision = (argv or sys.argv[1:])[:2]
    info = HfApi().model_info(repo, revision=revision, files_metadata=True)
    expected = {s.rfilename: s.size for s in info.siblings if s.size is not None}
    local = Path(snapshot_download(repo, revision=revision))
    for _ in range(3):
        bad = mismatched(local, expected)
        if not bad:
            print(local)
            return 0
        print(f"re-downloading {len(bad)} file(s) with wrong size: {bad[:5]}", file=sys.stderr)
        for name in bad:
            hf_hub_download(repo, name, revision=revision, force_download=True)
    print(f"files still wrong after retries: {mismatched(local, expected)[:5]}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
