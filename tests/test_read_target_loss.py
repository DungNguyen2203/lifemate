import contextlib
import io
from importlib.machinery import ModuleSpec
import json
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import torch
except ImportError:
    torch = None

from tests.helpers import catalog_fixture
from tests.test_planner_training import record
from training import train_planner as training
from training.prepare_planner_data import _target


class CharacterTokenizer:
    """Deterministic offset fixture; production tokenizer is checked offline in the preflight."""
    is_fast = True

    def __call__(self, text, **kwargs):
        return {"input_ids": [ord(c) for c in text],
                "offset_mapping": [(i, i + 1) for i in range(len(text))]}


class ReadTargetTests(unittest.TestCase):
    def test_helper_import_does_not_require_train_module_side_effects(self):
        result = subprocess.run([sys.executable, '-c',
                                 'from training.read_target_loss import tokenize_read_target'],
                                cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def helpers(self):
        from training.read_target_loss import read_call_spans, tokenize_read_target
        return read_call_spans, tokenize_read_target

    def test_mixed_calls_cover_only_read_block_not_rationale_or_separator(self):
        spans_for, encode = self.helpers()
        calls = [{"name": "lamp.list", "arguments": {}},
                 {"name": "lamp.set", "arguments": {"id": "k"}}]
        tools = catalog_fixture()["apps"][0]["tools"]
        for fmt in ("json", "xml"):
            read, write = (_target(c, fmt) for c in calls)
            prefix = 'Mention lamp.list and <tool_call> here' + training.THINK_END
            text = prefix + read + '\n' + write
            spans = spans_for(text, calls, tools, prefix=prefix, target_format=fmt)
            self.assertEqual(spans, [(len(prefix), len(prefix) + len(read))])
            ids, mask = encode(CharacterTokenizer(), text, spans, 999)
            self.assertEqual(ids, [ord(c) for c in text] + [999])
            self.assertEqual(mask, [False] * len(prefix) + [True] * len(read)
                             + [False] * (len(write) + 2))

    def test_unknown_kind_and_target_mismatch_fail_closed(self):
        spans_for, _ = self.helpers()
        call = {"name": "x", "arguments": {}}
        for tools in ([], [{"name": "x"}], [{"name": "x", "kind": "unknown"}],
                      [{"name": "x", "kind": "read"}] * 2):
            with self.subTest(tools=tools), self.assertRaises(ValueError):
                spans_for(_target(call), [call], tools)
        with self.assertRaises(ValueError):
            spans_for(_target(call)[:-1], [call], [{"name": "x", "kind": "read"}])

    def test_unicode_offsets_and_end_token_remain_aligned(self):
        _, encode = self.helpers()
        self.assertEqual(encode(CharacterTokenizer(), 'aế🙂z', [(1, 3)], 999),
                         ([97, ord('ế'), ord('🙂'), 122, 999], [False, True, True, False, False]))

    def test_cross_boundary_truncated_or_missing_offsets_rejected(self):
        _, encode = self.helpers()
        class OffsetFixture:
            is_fast = True
            def __init__(self, offsets):
                self.offsets = offsets
            def __call__(self, text, **kwargs):
                return {'input_ids': list(range(len(self.offsets))), 'offset_mapping': self.offsets}
        for offsets in ([(0, 2), (2, 4)], [(0, 1), (1, 2)], [(0, 1), (2, 4)], [(0, 0), (1, 4)]):
            with self.subTest(offsets=offsets), self.assertRaises(ValueError):
                encode(OffsetFixture(offsets), 'abcd', [(1, 3)], 999)
        with self.assertRaises(ValueError):
            encode(CharacterTokenizer(), 'abcd', [(0, 5)], 999)

    def test_builder_metadata_tracks_renamed_catalog_and_preserves_examples(self):
        from training.train_planner import AugmentConfig
        rows = [record('r', [{'name': 'lamp.list', 'arguments': {}},
                             {'name': 'lamp.set', 'arguments': {'id': 'k'}}])]
        kwargs = dict(augment=AugmentConfig(rename_prob=1, shuffle_tools=True, recovery_prob=1),
                      thinking=True, rationales={'r#0': 'read in rationale'}, think_max_step=0,
                      target_format='xml')
        plain = training.build_examples(rows, catalog_fixture(), {'r'}, **kwargs)
        marked = training.build_examples(rows, catalog_fixture(), {'r'}, read_loss=True, **kwargs)
        self.assertEqual(plain, [{k: v for k, v in e.items() if k != 'read_spans'} for e in marked])
        self.assertEqual(marked[0]['read_spans'], [(len('read in rationale' + training.THINK_END),
                                                   len(marked[0]['target']))])
        self.assertTrue(all(e['read_spans'] == [] for e in marked[1:]))
        rows[0]['no_target_steps'] = [0]
        masked = training.build_examples(rows, catalog_fixture(), {'r'}, read_loss=True, **kwargs)
        self.assertTrue(all(not e['read_spans'] for e in masked))

    @unittest.skipIf(torch is None, 'torch not installed')
    def test_exact_loss_and_gradients_keep_original_target_denominators(self):
        values = torch.tensor([2., 3., 5., 7., 11.], requires_grad=True)
        spans = [(2, 3, 0, [False, True, False]), (7, 2, 0, [True, False])]
        loss = training.packed_loss_from(values, spans, read_loss_weight=2)
        self.assertAlmostEqual(loss.item(), 13 / 3 + 25 / 2, places=5)
        loss.backward()
        torch.testing.assert_close(values.grad, torch.tensor([1/3, 2/3, 1/3, 1., .5]))
        baseline = training.packed_loss_from(values.detach(), [(2, 3), (7, 2)])
        unchanged = training.packed_loss_from(values.detach(), spans, read_loss_weight=1)
        self.assertTrue(torch.equal(baseline, unchanged))

    @unittest.skipIf(torch is None, 'torch not installed')
    def test_packing_keeps_masks_and_shifted_loss_ignores_prompt_and_observations(self):
        data = [('a', [1, 2], [3, 4], 0, [True, False]),
                ('a', [1, 2, 3, 4, 5], [6], 0, [False])]
        (seq, spans), = training.pack_examples(data)
        self.assertEqual(spans, [(2, 2, 0, [True, False]), (5, 1, 0, [False])])
        class Model(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.logits = torch.nn.Parameter(torch.arange(49, dtype=torch.float32).reshape(7, 7) / 9)
            def forward(self, input_ids, logits_to_keep):
                return type('Out', (), {'logits': self.logits[logits_to_keep].unsqueeze(0)})()
        model = Model()
        loss = training.packed_loss(model, seq, spans, device='cpu', read_loss_weight=2)
        ce = torch.nn.functional.cross_entropy(model.logits[[1, 2, 4]], torch.tensor([3, 4, 6]), reduction='none')
        torch.testing.assert_close(loss, (2*ce[0]+ce[1])/2 + ce[2])
        loss.backward()
        self.assertEqual(model.logits.grad[[0, 3, 5, 6]].abs().sum().item(), 0)

    @unittest.skipIf(torch is None, 'torch not installed')
    def test_missing_misaligned_or_rationale_masks_rejected(self):
        for spans in ([(1, 2)], [(1, 2, 0, [True])], [(1, 2, 1, [True, False])]):
            with self.subTest(spans=spans), self.assertRaises(ValueError):
                training.packed_loss_from(torch.ones(2), spans, read_loss_weight=2)

    def test_cli_defaults_and_optin_scope(self):
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / 'config.json'
            config.write_text('{}', encoding='utf-8')
            args = ['train', '--data-root', folder, '--split-file', folder,
                    '--out', folder, '--config', str(config)]
            with patch.object(training, 'train') as train:
                training.main(args)
                self.assertEqual(train.call_args.args[0].read_loss_weight, 1)
                training.main(args + ['--read-loss-weight', '2'])
                self.assertEqual(train.call_args.args[0].read_loss_weight, 2)
            for extra in (['--read-loss-weight', '3'], ['--read-loss-weight', 'nan'],
                          ['--read-loss-weight', '2', '--rationale-weight', '.2'],
                          ['--read-loss-weight', '2', '--kd-logits', 'x'],
                          ['--read-loss-weight', '2', '--extra-records', 'x', '--extra-catalog', 'y']):
                with self.subTest(extra=extra), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    training.main(args + extra)
            for mode in ('eval', 'kd-dump'):
                with self.subTest(mode=mode), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    training.main([mode, *args[1:], '--read-loss-weight', '2'])

    @unittest.skipIf(torch is None, 'torch not installed')
    def test_train_loop_encodes_masks_accumulates_clips_and_updates_toy_cpu_parameters(self):
        """Exercise the actual train loop; replace only model/tokenizer loading, rendering and CUDA.

        Removing the read mask, wrong causal shift, lost multiplier, or omitted grad_accum
        division changes the observed gradient before clipping. No pretrained model is loaded.
        """
        # Model/tokenizer/adapter loading are boundaries, outside this CPU loss test.
        # Restore only these keys; patch.dict(sys.modules) would remove lazily loaded
        # torch modules and cause duplicate native-library registration later.
        peft = ModuleType('peft')
        peft.__spec__ = ModuleSpec('peft', loader=None)
        peft.LoraConfig = lambda **kw: kw
        peft.get_peft_model = lambda model, config: model
        transformers = ModuleType('transformers')
        transformers.__spec__ = ModuleSpec('transformers', loader=None)
        previous_modules = {name: sys.modules.get(name) for name in ('peft', 'transformers')}
        sys.modules.update(peft=peft, transformers=transformers)
        def restore_modules():
            for name, original in previous_modules.items():
                if original is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = original
        self.addCleanup(restore_modules)
        class Tokens(dict):
            @property
            def input_ids(self):
                return self['input_ids']

        class Tokenizer(CharacterTokenizer):
            def __call__(self, text, **kwargs):
                return Tokens(input_ids=[ord(c) % 13 for c in text],
                              offset_mapping=[(i, i + 1) for i in range(len(text))])
            def convert_tokens_to_ids(self, token):
                return 12

        class Toy(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.values = torch.nn.Parameter(torch.linspace(-.5, .5, 13))
                self.config = SimpleNamespace(use_cache=True)
            def cuda(self):
                return self
            def enable_input_require_grads(self):
                pass
            def gradient_checkpointing_enable(self):
                pass
            def gradient_checkpointing_disable(self):
                pass
            def save_pretrained(self, path):
                pass
            def forward(self, input_ids, logits_to_keep):
                return SimpleNamespace(logits=self.values.expand(1, len(logits_to_keep), 13))

        rows = [record('r', [{'name': 'lamp.list', 'arguments': {}},
                             {'name': 'lamp.set', 'arguments': {'id': 'k'}}])]
        tokenizer = Tokenizer()
        actual_loss = training.packed_loss
        clip = torch.nn.utils.clip_grad_norm_
        results = {}
        for weight in (1, 2):
            toy, gradients, captured = Toy(), [], []
            def cpu_loss(model, seq, spans, **kwargs):
                captured.append((seq, spans))
                return actual_loss(model, seq, spans, device='cpu', **kwargs)
            def observe_clip(params, max_norm):
                params = list(params)
                gradients.append(params[0].grad.detach().clone())
                return clip(params, max_norm)
            # Fixed rendered prompt keeps each target separate, so grad_accum combines
            # three real chains. Prefix packing is exercised by the separate test above.
            with tempfile.TemporaryDirectory() as folder:
                config = Path(folder) / 'config.json'
                config.write_text('{"repo":"toy-only","revision":"fixture"}', encoding='utf-8')
                transformers.AutoTokenizer = SimpleNamespace(from_pretrained=lambda *a, **k: tokenizer)
                transformers.AutoModelForCausalLM = SimpleNamespace(from_pretrained=lambda *a, **k: toy)
                transformers.get_linear_schedule_with_warmup = lambda *a: SimpleNamespace(step=lambda: None)
                with patch.object(training, '_load', return_value=(rows, catalog_fixture(), {'train': ['r']})), \
                     patch.object(training, 'render_prompt', return_value=('prompt', 6)), \
                     patch.object(training, 'packed_loss', side_effect=cpu_loss), \
                     patch.object(torch.nn.utils, 'clip_grad_norm_', side_effect=observe_clip), \
                     contextlib.redirect_stdout(io.StringIO()):
                    training.main(['train', '--data-root', folder, '--split-file', folder,
                                   '--out', str(Path(folder) / 'run'), '--config', str(config),
                                   '--read-loss-weight', str(weight), '--grad-accum', '8', '--no-merge'])
                log = [json.loads(s) for s in (Path(folder) / 'run/train_log.jsonl').read_text().splitlines()]
                self.assertEqual(log[-1]['steps'], 1)  # final partial accumulation flush
            # Independently compute one mean per original target, never a global token mean.
            expected_model = Toy()
            plain = training.build_examples(rows, catalog_fixture(), {'r'})
            expected = 0
            for index, example in enumerate(plain):
                labels = torch.tensor(tokenizer(example['target']).input_ids + [12])
                ce = torch.nn.functional.cross_entropy(expected_model.values.expand(len(labels), 13), labels, reduction='none')
                weights = torch.ones(len(labels))
                if index == 0:
                    weights[:-1] = weight
                expected = expected + (ce * weights).mean() / 8
            expected.backward()
            self.assertEqual(len(gradients), 1)
            torch.testing.assert_close(gradients[0], expected_model.values.grad)
            clip(expected_model.parameters(), 1.)
            torch.optim.AdamW(expected_model.parameters(), lr=1e-4, weight_decay=0.).step()
            torch.testing.assert_close(toy.values, expected_model.values)
            self.assertTrue(all(len(span) == (4 if weight == 2 else 3) for _, spans in captured for span in spans))
            results[weight] = gradients[0]
        self.assertFalse(torch.allclose(results[1], results[2]))

    @unittest.skipIf(torch is None, 'torch not installed')
    def test_read_fraction_does_not_determine_loss_or_gradient_scale(self):
        # Both cases have one read token of two, but different token losses.
        # Weighted loss ratios are 1.2 vs 1.8; weighting also changes gradient direction.
        ratios = []
        for read_base, other_base in ((1., 4.), (4., 1.)):
            theta = torch.tensor([0., 0.], requires_grad=True)
            losses = torch.stack((read_base + theta[0], other_base - 2 * theta[1]))
            spans = [(1, 2, 0, [True, False])]
            one = training.packed_loss_from(losses, spans)
            two = training.packed_loss_from(losses, spans, read_loss_weight=2)
            g1, = torch.autograd.grad(one, theta, retain_graph=True)
            g2, = torch.autograd.grad(two, theta)
            torch.testing.assert_close(g1, torch.tensor([.5, -1.]))
            torch.testing.assert_close(g2, torch.tensor([1., -1.]))
            ratios.append(two.item() / one.item())
        self.assertAlmostEqual(ratios[0], 1.2)
        self.assertAlmostEqual(ratios[1], 1.8)

    def test_unicode_byte_offsets_may_overlap_within_read_region(self):
        _, encode = self.helpers()
        class ByteOffsets:
            is_fast = True
            def __call__(self, text, **kwargs):
                return {'input_ids': [1, 2, 3, 4], 'offset_mapping': [(0, 1), (1, 2), (1, 2), (2, 3)]}
        self.assertEqual(encode(ByteOffsets(), 'aếz', [(1, 2)], 9),
                         ([1, 2, 3, 4, 9], [False, True, True, False, False]))


if __name__ == '__main__':
    unittest.main()
