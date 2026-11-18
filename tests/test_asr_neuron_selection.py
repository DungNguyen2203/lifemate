import unittest

from training.asr_neuron_selection import (
    choose_on_v,
    effect_score,
    exact_mcnemar,
    matched_controls,
)


class SelectionTests(unittest.TestCase):
    def test_sentence_and_entity_repairs_are_independent(self):
        from training.asr_neuron_evaluate import compare, metrics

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

    def test_paired_transcripts_keep_spelling_and_partial_repairs_separate(self):
        from training.asr_neuron_evaluate import transcript_changes

        base = {"a": {"hyp": "Xin chào!"}, "b": {"hyp": "đóng máy hôm kia"}, "c": {"hyp": "chào"}}
        hook = {"a": {"hyp": "xin chào"}, "b": {"hyp": "mở máy hôm kia"}, "c": {"hyp": "chào"}}
        records = {
            "a": {"audio_text": "xin chào"},
            "b": {"audio_text": "mở máy hôm nay"},
            "c": {"audio_text": "chào"},
        }
        self.assertEqual(
            transcript_changes(base, hook, records),
            {
                "raw_changed": 2,
                "normalized_changed": 1,
                "both_wrong_fewer_edits": 1,
                "both_wrong_same_edits_changed": 0,
                "both_wrong_more_edits": 0,
            },
        )

    def test_persona_sensitivity_recomputes_counts_after_removing_each_group(self):
        from training.asr_neuron_evaluate import persona_sensitivity

        def row(g, error):
            return {
                "persona": g,
                "edits": int(error),
                "words": 2,
                "char_edits": int(error),
                "chars": 3,
                "exact": error,
                "entity": error,
            }

        base = {"a": row("p", True), "b": row("p", False), "c": row("q", False)}
        hook = {"a": row("p", False), "b": row("p", False), "c": row("q", True)}
        result = persona_sensitivity(base, hook)
        self.assertEqual(result["leave_one_out"]["p"]["entity"]["broken"], 1)
        self.assertEqual(result["leave_one_out"]["q"]["entity"]["fixed"], 1)
        self.assertEqual(result["leave_one_out"]["q"]["n"], 2)
        self.assertAlmostEqual(result["macro_entity_benefit_pp"], -25.0)

    def test_gate_never_promotes_a_margin_only_gain(self):
        rows = [
            {
                "fixed": 2,
                "broken": 2,
                "wer_pp": -0.2,
                "delta_margin": 1.0,
                "dose": 0.25,
                "side": "decoder",
                "layer": 2,
                "channel": 8,
            }
        ]
        self.assertIsNone(choose_on_v(rows))
        valid = dict(rows[0], fixed=3)
        self.assertEqual(choose_on_v([*rows, valid, dict(valid, dose=0.5)]), valid)
        self.assertIsNone(choose_on_v([dict(valid, wer_pp=0.31)]))

    def test_holdout_lock_detects_processor_and_generation_changes(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from training.asr_neuron_evaluate import evaluation_fingerprint

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "generation_config.json"
            config.write_text('{"num_beams": 5}', encoding="utf8")
            first = evaluation_fingerprint(root)
            config.write_text('{"num_beams": 1}', encoding="utf8")
            self.assertNotEqual(first, evaluation_fingerprint(root))
            (root / "tokenizer.json").write_text("{}", encoding="utf8")
            self.assertIn("tokenizer.json", evaluation_fingerprint(root)["processor_and_config"])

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
