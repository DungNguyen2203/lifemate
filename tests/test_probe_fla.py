import tempfile
import unittest
from pathlib import Path

import torch

from training.probe_fla import compare


def save(path, grads, fla, seconds):
    torch.save({"grads": grads, "meta": {"fla": fla, "step_seconds": [seconds]}}, path)


class ProbeFlaTests(unittest.TestCase):  # #108
    def test_pass_only_when_gradients_agree_and_one_side_used_fla(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, c = (str(Path(tmp) / n) for n in ("a.pt", "b.pt", "c.pt"))
            g = {"w": torch.ones(4)}
            save(a, {"w": torch.ones(4) * 1.01}, True, 1.0)
            save(b, g, False, 3.0)
            save(c, {"w": torch.ones(4) * 2}, True, 1.0)
            self.assertEqual(compare(a, b, 0.05), 0)
            self.assertEqual(compare(c, b, 0.05), 1)  # wrong gradients
            self.assertEqual(compare(b, b, 0.05), 1)  # fla was not actually used on either side

    def test_causal_conv1d_counts_as_a_different_kernel_set(self):  # #190: fla on both sides
        with tempfile.TemporaryDirectory() as tmp:
            a, b = str(Path(tmp) / "a.pt"), str(Path(tmp) / "b.pt")
            torch.save({"grads": {"w": torch.ones(4)}, "meta": {"fla": True, "causal_conv1d": True,
                                                                "step_seconds": [1.0]}}, a)
            save(b, {"w": torch.ones(4)}, True, 2.0)
            self.assertEqual(compare(a, b, 0.05), 0)


if __name__ == "__main__":
    unittest.main()
