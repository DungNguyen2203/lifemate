"""Exercise the hook, gradients and lens on a tiny random Whisper without downloading weights."""

import importlib.util
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import wave

from training.asr_neuron_pilot import forced_margin, inhibit_channel, investigate


@unittest.skipUnless(
    all(importlib.util.find_spec(p) is not None for p in ("torch", "transformers")),
    "requires local torch and transformers",
)
class TinyWhisperTests(unittest.TestCase):
    def test_true_lens_single_channel_and_batch_row_isolation(self):
        import torch
        from transformers import WhisperConfig, WhisperForConditionalGeneration
        from training.asr_neuron_refine import batch_deltas, inputs, integrated_dose, transfer_one_channel
        from lifemate.asr import read_wav

        torch.manual_seed(7)
        cfg = WhisperConfig(
            vocab_size=20,
            num_mel_bins=4,
            d_model=16,
            max_source_positions=8,
            max_target_positions=16,
            encoder_layers=2,
            decoder_layers=2,
            encoder_attention_heads=2,
            decoder_attention_heads=2,
            encoder_ffn_dim=32,
            decoder_ffn_dim=32,
            bos_token_id=1,
            decoder_start_token_id=1,
            eos_token_id=2,
            pad_token_id=0,
        )
        model = WhisperForConditionalGeneration(cfg).eval().requires_grad_(False)

        def processor(*args, **kwargs):
            return SimpleNamespace(input_features=torch.linspace(0, 1, 64).reshape(1, 4, 16))

        asr = SimpleNamespace(_processor=processor, _model=model, device="cpu")
        observed = {}

        def observer(side, layer, scores, mean_sq, fraction, mean):
            self.assertEqual(list(scores.shape), [32])
            self.assertTrue(torch.isfinite(mean_sq).all())
            self.assertTrue(torch.all((fraction >= 0) & (fraction <= 1)))
            observed[side, layer] = True

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tiny.wav"
            with wave.open(str(path), "wb") as w:
                w.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                w.writeframes(bytes(3200))
            target = ([1, 3], 4, 5)
            diag = investigate(asr, path, *target, observer=observer)
            self.assertTrue(diag["lens_matches"])
            self.assertEqual(len(observed), 4)
            ref = forced_margin(asr, path, *target)
            self.assertAlmostEqual(forced_margin(asr, path, *target, boost=8) - ref, 8, places=4)
            chan = {k: diag[k] for k in ("side", "layer", "channel")}
            layer = getattr(model.model, chan["side"]).layers[chan["layer"]].fc2
            cfgs = [dict(chan, dose=d) for d in (0.0, 0.25, 1.0)]
            batch = batch_deltas(asr, inputs(asr, read_wav(path), target[0]), target[1:], cfgs, 4)
            for candidate, delta in zip(cfgs, batch):
                with inhibit_channel(layer, chan["channel"], candidate["dose"]):
                    single = forced_margin(asr, path, *target) - ref
                self.assertAlmostEqual(delta, single, places=5)
            pcm = read_wav(path)
            integrated = integrated_dose(asr, inputs(asr, pcm, target[0]), target[1:], chan, 8)
            self.assertLess(integrated["residual"], 1e-4)
            self.assertAlmostEqual(transfer_one_channel(asr, pcm, pcm, target, chan, shift=False), 0, places=5)
