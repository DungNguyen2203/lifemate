import importlib.util
import unittest

from training.train_asr import speed_perturb


@unittest.skipUnless(importlib.util.find_spec("numpy"), "numpy is an ML extra")
class SpeedPerturbTests(unittest.TestCase):
    def test_length_scales_inversely_with_speed(self):
        import numpy as np

        wave = np.sin(np.linspace(0, 100, 16000)).astype(np.float32)
        self.assertEqual(len(speed_perturb(wave, 1.1)), 14545)
        self.assertEqual(len(speed_perturb(wave, 0.9)), 17778)
        same = speed_perturb(wave, 1.0)
        self.assertTrue(np.allclose(same, wave))
        self.assertEqual(same.dtype, np.float32)


if __name__ == "__main__":
    unittest.main()
