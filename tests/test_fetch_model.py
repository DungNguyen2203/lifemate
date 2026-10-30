import tempfile
import unittest
from pathlib import Path

from training.fetch_model import mismatched


class FetchModelTests(unittest.TestCase):  # #65: shards truncated while the Datastore was full (7459)
    def test_zero_length_truncated_and_missing_files_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ok.safetensors").write_bytes(b"x" * 10)
            (root / "empty.safetensors").write_bytes(b"")
            (root / "short.safetensors").write_bytes(b"x" * 3)
            expected = {"ok.safetensors": 10, "empty.safetensors": 10, "short.safetensors": 10, "gone.json": 2}
            self.assertEqual(mismatched(root, expected), ["empty.safetensors", "gone.json", "short.safetensors"])


if __name__ == "__main__":
    unittest.main()
