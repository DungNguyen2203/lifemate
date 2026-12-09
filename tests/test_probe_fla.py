import importlib.util
import tempfile
import unittest
from pathlib import Path

from training.probe_fla import compare


@unittest.skipUnless(importlib.util.find_spec("torch"), "torch is an ML extra")
class ProbeFlaTests(unittest.TestCase):  # #108
    def test_pass_only_when_gradients_agree_and_one_side_used_fla(self):
        import torch

        def save(path, grads, fla, seconds):
            torch.save({"grads": grads, "meta": {"fla": fla, "step_seconds": [seconds]}}, path)

        with tempfile.TemporaryDirectory() as tmp:
            a, b, c = (str(Path(tmp) / n) for n in ("a.pt", "b.pt", "c.pt"))
            g = {"w": torch.ones(4)}
            save(a, {"w": torch.ones(4) * 1.01}, True, 1.0)
            save(b, g, False, 3.0)
            save(c, {"w": torch.ones(4) * 2}, True, 1.0)
            self.assertEqual(compare(a, b, 0.05), 0)
            self.assertEqual(compare(c, b, 0.05), 1)  # wrong gradients
            self.assertEqual(compare(b, b, 0.05), 1)  # fla was not actually used on either side


if __name__ == "__main__":
    unittest.main()
