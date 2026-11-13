from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ML = all(importlib.util.find_spec(m) for m in ("torch", "safetensors"))
if ML:  # ML extras are not installed in CI (pip install -e .)
    import torch
    from safetensors.torch import save_file

    from training.wise_ft import combine, lora_deltas, merge_into, stream_merge, ties_delta


def adapter(folder: Path, a: torch.Tensor, b: torch.Tensor, r=2, alpha=4, **extra):
    folder.mkdir(parents=True)
    save_file({"base_model.model.model.layers.0.self_attn.q_proj.lora_A.weight": a,
               "base_model.model.model.layers.0.self_attn.q_proj.lora_B.weight": b}, str(folder / "adapter_model.safetensors"))
    (folder / "adapter_config.json").write_text(json.dumps({"r": r, "lora_alpha": alpha, "use_rslora": False,
                                                            "rank_pattern": {}, "alpha_pattern": {}, **extra}))
    return folder


class AlphaListTests(unittest.TestCase):  # 2910 P3: one run merges several alphas
    def test_parse_and_output_layout(self):
        from training.wise_ft import alpha_outputs, parse_alphas
        self.assertEqual(parse_alphas("0.6,0.8,1.0"), [0.6, 0.8, 1.0])
        self.assertEqual(alpha_outputs([0.8], Path("o")), [(0.8, Path("o"))])
        self.assertEqual(alpha_outputs([0.6, 1.0], Path("o")), [(0.6, Path("o/alpha_0.6")), (1.0, Path("o/alpha_1"))])
        with self.assertRaises(ValueError):
            parse_alphas("0,1")


@unittest.skipUnless(ML, "torch/safetensors are ML extras")
class WiseFtTests(unittest.TestCase):  # P3 (#87)
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        torch.manual_seed(0)
        self.a1, self.b1 = torch.randn(2, 3), torch.randn(4, 2)
        self.a2, self.b2 = torch.randn(2, 3), torch.randn(4, 2)

    def test_delta_is_scaled_b_times_a_under_the_base_key(self):
        deltas = lora_deltas(adapter(self.root / "e1", self.a1, self.b1))
        self.assertEqual(list(deltas), ["model.layers.0.self_attn.q_proj.weight"])
        torch.testing.assert_close(deltas["model.layers.0.self_attn.q_proj.weight"], 2.0 * self.b1 @ self.a1)

    def test_combine_averages_adapters_and_scales_by_alpha(self):
        d1 = lora_deltas(adapter(self.root / "e1", self.a1, self.b1))
        d2 = lora_deltas(adapter(self.root / "e2", self.a2, self.b2))
        key = "model.layers.0.self_attn.q_proj.weight"
        torch.testing.assert_close(combine([d1, d2], 0.6)[key], 0.6 * (d1[key] + d2[key]) / 2)
        with self.assertRaises(ValueError):
            combine([d1, {}], 1.0)  # adapters must cover the same modules

    def test_merge_adds_in_float32_and_keeps_dtype(self):
        key = "model.layers.0.self_attn.q_proj.weight"
        weights = {key: torch.zeros(4, 3, dtype=torch.bfloat16), "other.weight": torch.ones(2, dtype=torch.bfloat16)}
        delta = {key: torch.full((4, 3), 0.5)}
        merge_into(weights, delta)
        self.assertEqual(weights[key].dtype, torch.bfloat16)
        self.assertTrue(torch.all(weights[key] == 0.5))
        self.assertTrue(torch.all(weights["other.weight"] == 1))
        with self.assertRaises(KeyError):
            merge_into(weights, {"missing.weight": torch.zeros(1)})

    def test_stream_merge_equals_combine_then_merge(self):
        key = "model.layers.0.self_attn.q_proj.weight"
        e1, e2 = adapter(self.root / "e1", self.a1, self.b1), adapter(self.root / "e2", self.a2, self.b2)
        expected = {key: torch.zeros(4, 3)}
        merge_into(expected, combine([lora_deltas(e1), lora_deltas(e2)], 0.8))
        got = {key: torch.zeros(4, 3)}
        self.assertEqual(stream_merge(got, [e1, e2], 0.8), 1)
        torch.testing.assert_close(got[key], expected[key])

    def test_ties_trims_elects_sign_and_averages_agreeing(self):
        d1, d2 = torch.tensor([3.0, -1.0, 0.5, 2.0]), torch.tensor([2.0, 1.0, -4.0, -0.1])
        # density 0.5 keeps top-2 |delta| per adapter: [3,0,0,2], [2,0,-4,0]; sign of sum [+,0,-,+]
        torch.testing.assert_close(ties_delta([d1, d2], 0.5), torch.tensor([2.5, 0.0, -4.0, 2.0]))

    def test_stream_merge_ties_with_density_one_and_same_sign_equals_mean(self):
        key = "model.layers.0.self_attn.q_proj.weight"
        e1, e2 = adapter(self.root / "t1", self.a1, self.b1), adapter(self.root / "t2", self.a1, 2 * self.b1)
        plain, ties = {key: torch.zeros(4, 3)}, {key: torch.zeros(4, 3)}
        stream_merge(plain, [e1, e2], 1.2)
        stream_merge(ties, [e1, e2], 1.2, ties=1.0)
        torch.testing.assert_close(ties[key], plain[key])

    def test_unsupported_lora_variants_rejected(self):
        with self.assertRaises(ValueError):
            lora_deltas(adapter(self.root / "rs", self.a1, self.b1, use_rslora=True))
        with self.assertRaises(ValueError):
            lora_deltas(adapter(self.root / "rp", self.a1, self.b1, rank_pattern={"q_proj": 4}))


if __name__ == "__main__":
    unittest.main()
