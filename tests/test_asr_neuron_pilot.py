import unittest

from training.asr_neuron_pilot import first_divergence, paired_changes, inhibit_channel


class PilotTests(unittest.TestCase):
    def test_divergence_uses_same_nonempty_prefix_and_compares_eos(self):
        self.assertEqual(first_divergence([9, 8, 5, 2], [9, 8, 5, 7, 2]), ([9, 8, 5], 2, 7))
        self.assertIsNone(first_divergence([9, 2], [9, 2]))
        with self.assertRaises(ValueError):
            first_divergence([1, 2], [9, 2])

    def test_counts_regressions_and_recovers_only_paired_ids(self):
        self.assertEqual(paired_changes({"a": True, "b": False, "c": True},
                                        {"b": True, "a": False, "c": True}),
                         {"fixed": 1, "broken": 1, "still_wrong": 1, "still_right": 0})
        with self.assertRaises(ValueError):
            paired_changes({"a": True}, {"b": False})

    def test_hook_acts_on_one_channel_all_beams_and_cleans_up_after_exception(self):
        import torch
        layer = torch.nn.Identity()
        x = torch.arange(24, dtype=torch.float32).reshape(2, 3, 4)
        original = x.clone()
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            with inhibit_channel(layer, 1, 0.5) as stats:
                y = layer(x)
                self.assertTrue(torch.equal(y[..., 1], x[..., 1] / 2))
                self.assertTrue(torch.equal(y[..., [0, 2, 3]], x[..., [0, 2, 3]]))
                self.assertEqual(stats["calls"], 1)
                raise RuntimeError("interrupted")
        self.assertTrue(torch.equal(original, x))
        self.assertTrue(torch.equal(layer(x), x))

    def test_rejects_invalid_dose(self):
        import torch
        with self.assertRaises(ValueError):
            with inhibit_channel(torch.nn.Identity(), 1, 1.2):
                pass
