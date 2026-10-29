import json
import tempfile
import unittest
from pathlib import Path

import torch
from safetensors.torch import load_file, save_file

from training.average_asr import average_checkpoints


def ckpt(folder: Path, value: float, extra: str = "x"):
    folder.mkdir(parents=True)
    save_file({"w": torch.full((2, 2), value, dtype=torch.float16), "step": torch.tensor([1], dtype=torch.int64)},
              str(folder / "model.safetensors"))
    (folder / "config.json").write_text(json.dumps({"extra": extra}))
    (folder / "tokenizer.json").write_text("{}")
    return folder


class AverageAsrTests(unittest.TestCase):  # #120: weight averaging of the last ASR checkpoints
    def test_float_tensors_are_averaged_other_files_copied_from_the_last(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = average_checkpoints([ckpt(root / "e5", 1.0, "first"), ckpt(root / "e6", 2.0, "last")], root / "avg")
            weights = load_file(str(out / "model.safetensors"))
            self.assertEqual(weights["w"].dtype, torch.float16)
            self.assertTrue(torch.all(weights["w"] == 1.5))
            self.assertEqual(weights["step"].tolist(), [1])  # integer tensors kept, not averaged
            self.assertEqual(json.loads((out / "config.json").read_text())["extra"], "last")
            self.assertTrue((out / "tokenizer.json").is_file())
            with self.assertRaises(FileExistsError):
                average_checkpoints([root / "e5", root / "e6"], root / "avg")

    def test_mismatched_checkpoints_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            other = root / "o"
            other.mkdir()
            save_file({"v": torch.zeros(1, dtype=torch.float16)}, str(other / "model.safetensors"))
            with self.assertRaises(ValueError):
                average_checkpoints([ckpt(root / "a", 1.0), other], root / "avg")


if __name__ == "__main__":
    unittest.main()
