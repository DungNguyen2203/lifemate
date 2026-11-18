import unittest

from training.asr_neuron_selection import choose_on_v, effect_score, exact_mcnemar, matched_controls


class SelectionTests(unittest.TestCase):
    def test_sentence_and_entity_repairs_are_independent(self):
        from training.asr_neuron_evaluate import metrics, compare

        context = {"current_time": "2026-11-18T12:00:00", "user_profile": {"name": "pilot"}}
        records = {
            "a": {"audio_text": "mở nhạc", "context": context, "label": {"tool_calls": []}},
            "b": {"audio_text": "xin chào", "context": context, "label": {"tool_calls": []}},
        }
        before = metrics({"a": {"hyp": "tắt nhạc"}, "b": {"hyp": "xin chào"}}, records, {})
        after = metrics({"a": {"hyp": "mở nhạc"}, "b": {"hyp": "xin chào nhé"}}, records, {})
        r = compare(before, after)
        self.assertEqual((r["entity"]["fixed"], r["entity"]["broken"]), (1, 0))
        self.assertEqual((r["exact"]["fixed"], r["exact"]["broken"]), (1, 1))

    def test_gate_never_promotes_a_margin_only_gain(self):
        rows = [
            dict(
                fixed=2,
                broken=2,
                wer_pp=-0.2,
                delta_margin=1.0,
                dose=0.25,
                side="decoder",
                layer=2,
                channel=8,
            )
        ]
        self.assertIsNone(choose_on_v(rows))
        valid = dict(rows[0], fixed=3)
        self.assertEqual(choose_on_v([*rows, valid, dict(valid, dose=0.5)]), valid)
        self.assertIsNone(choose_on_v([dict(valid, wer_pp=0.31)]))

    def test_exact_counts_and_signed_effect(self):
        self.assertAlmostEqual(exact_mcnemar(6, 0), 0.03125)
        self.assertAlmostEqual(exact_mcnemar(8, 2), 0.109375)
        self.assertEqual(exact_mcnemar(0, 0), 1)
        self.assertAlmostEqual(effect_score([1, 3], [1, -2]), 1)

    def test_random_controls_are_distinct_and_exclude_shortlisted_channels(self):
        import numpy as np

        rng = np.random.default_rng(7)
        rms = rng.random(100)
        freq = rng.random(100)
        a = matched_controls(rms, freq, 7, {2, 7, 9}, seed=104)
        self.assertEqual(a, matched_controls(rms, freq, 7, {2, 7, 9}, seed=104))
        self.assertEqual(len(set(a)), 20)
        self.assertFalse(set(a) & {2, 7, 9})
