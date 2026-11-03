import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path

from lifemate.model_audit import audit, safetensors_parameters


def write_safetensors(path: Path, tensors: dict):
    """Minimal safetensors file: 8-byte header length, JSON header, raw bytes (zeros)."""
    header, offset = {"__metadata__": {"format": "pt"}}, 0
    sizes = {"F32": 4, "BF16": 2, "F16": 2}
    for name, (dtype, shape) in tensors.items():
        n = sizes[dtype]
        for d in shape:
            n *= d
        header[name] = {"dtype": dtype, "shape": shape, "data_offsets": [offset, offset + n]}
        offset += n
    raw = json.dumps(header).encode()
    path.write_bytes(struct.pack("<Q", len(raw)) + raw + bytes(offset))


class ModelAuditTests(unittest.TestCase):  # R7 (#92)
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_counts_every_tensor_from_headers_only(self):
        write_safetensors(self.root / "a.safetensors", {"w": ("BF16", [4, 3]), "b": ("F32", [3])})
        self.assertEqual(safetensors_parameters(self.root / "a.safetensors"), 15)

    def test_audit_sums_shards_hashes_files_and_checks_limits(self):
        llm, asr = self.root / "llm", self.root / "asr"
        llm.mkdir(), asr.mkdir()
        write_safetensors(llm / "model-00001.safetensors", {"x": ("BF16", [10, 10])})
        write_safetensors(llm / "model-00002.safetensors", {"y": ("BF16", [5])})
        (llm / "config.json").write_text("{}")
        write_safetensors(asr / "model.safetensors", {"z": ("F16", [7])})
        report = audit({"llm": llm, "asr": asr}, llm_limit=106, total_limit=200)
        self.assertEqual(report["components"]["llm"]["parameters"], 105)
        self.assertEqual(report["total_parameters"], 112)
        self.assertTrue(report["within_limits"])
        sha = hashlib.sha256((llm / "config.json").read_bytes()).hexdigest()
        self.assertEqual(report["components"]["llm"]["files"]["config.json"]["sha256"], sha)
        self.assertFalse(audit({"llm": llm, "asr": asr}, llm_limit=105, total_limit=200)["within_limits"])  # strict <

    def test_folder_without_safetensors_is_an_error(self):
        (self.root / "empty").mkdir()
        with self.assertRaises(ValueError):
            audit({"llm": self.root / "empty"})


class DockerfileTests(unittest.TestCase):  # R7: offline, writable caches, audited weights, pinned versions
    def test_image_invariants(self):
        text = (Path(__file__).resolve().parents[1] / "Dockerfile").read_text(encoding="utf-8")
        for needle in ("HF_HUB_OFFLINE=1", "TRANSFORMERS_OFFLINE=1", "TRITON_CACHE_DIR=/tmp/triton",
                       "torch==2.11.0", "python -m lifemate.model_audit",
                       # #211: everything but torch from the checksummed, pinned `wheels` context, never an index
                       "sha256sum -c SHA256SUMS", "--no-index", "-r /wheels/requirements.txt"):
            self.assertIn(needle, text)
        for line in text.splitlines():
            if "pip install" in line:
                self.assertNotRegex(line, r"\b(torch|transformers) ")  # every package pinned with ==

    def test_wheel_pins_come_from_the_scoring_venv(self):  # #211: hpc/docker_wheels.sh writes requirements.txt
        script = (Path(__file__).resolve().parents[1] / "hpc" / "docker_wheels.sh").read_text(encoding="utf-8")
        for needle in ('"transformers"', '"fla-core"', '"flash-linear-attention"', "--no-deps",
                       "--only-binary=:all:", "--python-version 3.12", "SHA256SUMS"):
            self.assertIn(needle, script)


if __name__ == "__main__":
    unittest.main()
