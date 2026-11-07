import hashlib
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from training import analyze_ftd as workflow
from training.compare_runs import compare


class FtdAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ids = ['train_a', 'train_b', 'train_c']
        self.expected = self.write('ids.json', self.ids)
        self.a = self.evaluation('a.json', [0, .5, 1])
        self.b = self.evaluation('b.json', [.5, .5, .5])

    def write(self, name, data, jsonl=False):
        path = self.root / name
        path.write_text('\n'.join(json.dumps(r) for r in data) if jsonl else json.dumps(data), encoding='utf-8')
        return path

    def evaluation(self, name, scores):
        return self.write(name, {'samples': len(scores), 'scored': len(scores), 'per_sample': [
            {'id': i, 'score': s, 'hash_match': s == 1} for i, s in zip(self.ids, scores)]})

    def run_analysis(self, **kwargs):
        return workflow.analyze(self.a, self.b, self.expected, expected_count=3,
                                samples=100, seed=7, **kwargs)

    def manifest(self, name, evaluation, **overrides):
        predictions = [{'id': i, 'tool_calls': [], 'state_hash': 'hash'} for i in self.ids]
        journal = [{'fingerprint': 'opaque-composite-hash'}]
        for row in predictions:
            journal += [{'id': row['id'], 'event': 'started'},
                        {'id': row['id'], 'event': 'ok', 'status': 'ok', 'seconds': 1., 'row': row}]
        artifacts = {
            'predictions': self.write(name + '-pred.jsonl', predictions, True).name,
            'journal': self.write(name + '-journal.jsonl', journal, True).name,
            'asr_config': self.write(name + '-asr.json', {'repo': 'asr6462', 'num_beams': 5}).name,
            'llm_config': self.write(name + '-llm.json', {'repo': name, 'prompt_version': 'v3'}).name,
        }
        data = {'artifacts': artifacts, 'metadata': {
            'source': 'source1', 'evaluator': 'eval1', 'sdk': 'sdk1',
            'training_seeds': [27, 28], 'recipe': 'B', 'evidence': 'fixture owner receipt'},
            'completion': {'status': 'completed', 'evidence': 'fixture owner confirmation',
                           'observed_at': '2026-11-07T10:00:00Z',
                           'eval_sha256': hashlib.sha256(evaluation.read_bytes()).hexdigest()}}
        data.update(overrides)
        return self.write(name + '-manifest.json', data)

    def test_full_comparison_reuses_bootstrap_and_missing_metadata_is_unknown(self):
        result, examples = self.run_analysis()
        self.assertEqual(result['full'], compare(dict(zip(self.ids, [0, .5, 1])),
                                                dict(zip(self.ids, [.5, .5, .5])), samples=100, seed=7))
        self.assertEqual((result['full']['wins'], result['full']['losses'], result['full']['ties']), (1, 1, 1))
        self.assertEqual(result['runs']['a']['completion']['status'], 'UNKNOWN')
        self.assertEqual(result['compatibility']['status'], 'INCOMPLETE')
        self.assertEqual(result['gate']['status'], 'UNRESOLVED_OWNER_PRIMARY')
        self.assertEqual(examples, [])
        self.assertEqual(result['inputs'][str(self.a.resolve())]['sha256'], hashlib.sha256(self.a.read_bytes()).hexdigest())
        self.assertEqual(result['tooling']['sha256']['analyze_ftd.py'],
                         hashlib.sha256(Path(workflow.__file__).read_bytes()).hexdigest())

    def test_full_manifest_rejects_same_size_wrong_ids_and_incomplete_pairs(self):
        for ids in (['train_a', 'train_b', 'wrong'], ['train_a', 'train_b'], ['train_a'] * 3):
            self.write('ids.json', ids)
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.run_analysis()
        self.write('ids.json', self.ids)
        self.evaluation('b.json', [.5, .5])
        with self.assertRaises(ValueError):
            self.run_analysis()

    def test_rejects_duplicate_missing_nonfinite_and_out_of_range_scores(self):
        for bad in (None, True, float('nan'), float('inf'), -1, 1.1):
            self.evaluation('b.json', [.5, bad, .5])
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.run_analysis()
        rows = [{'id': i, 'score': 0} for i in ['train_a', 'train_a', 'train_c']]
        self.write('b.json', {'per_sample': rows})
        with self.assertRaises(ValueError):
            self.run_analysis()

    def test_subsets_do_not_mask_full_coverage_and_exposure_is_explicit(self):
        sub = self.write('subset.json', {'name': 't40', 'ids': ['train_b', 'train_a'],
                                        'exposure': 'labeler-selection-used', 'evidence': 'owner comment'})
        result, _ = self.run_analysis(subsets=[sub])
        self.assertEqual(result['subsets']['t40']['comparison']['delta_x100'], 25)
        self.assertEqual(result['subsets']['t40']['exposure'], 'labeler-selection-used')
        self.assertEqual(result['full']['samples'], 3)
        self.evaluation('b.json', [.5, .5])
        with self.assertRaises(ValueError):
            self.run_analysis(subsets=[sub])

    def test_missing_subset_ids_or_duplicate_subset_names_rejected(self):
        sub = self.write('subset.json', {'name': 't40', 'ids': ['absent']})
        with self.assertRaises(ValueError):
            self.run_analysis(subsets=[sub])
        self.write('subset.json', {'name': 't40', 'ids': ['train_a']})
        with self.assertRaises(ValueError):
            self.run_analysis(subsets=[sub, sub])

    def test_completion_needs_pinned_evidence_and_all_terminal_rows(self):
        ma, mb = self.manifest('a', self.a), self.manifest('b', self.b)
        result, _ = self.run_analysis(a_manifest=ma, b_manifest=mb)
        self.assertEqual(result['runs']['a']['completion']['status'], 'REPORTED_COMPLETE')
        self.assertEqual(result['runs']['a']['journal']['terminal_rows'], 3)
        self.assertEqual(result['compatibility']['status'], 'MATCH_REPORTED')
        self.assertEqual(result['gate']['status'], 'UNRESOLVED_OWNER_PRIMARY')
        data = json.loads(mb.read_text())
        data['completion']['eval_sha256'] = 'wrong'
        self.write(mb.name, data)
        with self.assertRaisesRegex(ValueError, 'completion.*checksum'):
            self.run_analysis(a_manifest=ma, b_manifest=mb)

    def test_complete_files_without_receipt_do_not_establish_completion(self):
        ma = self.manifest('a', self.a, completion={})
        result, _ = self.run_analysis(a_manifest=ma)
        self.assertEqual(result['runs']['a']['completion']['status'], 'UNKNOWN')
        self.assertEqual(result['runs']['a']['journal']['terminal_rows'], 3)

    def test_prediction_and_journal_duplicates_partial_and_parity_rejected(self):
        for mode in ('duplicate_prediction', 'duplicate_terminal', 'missing_terminal', 'parity', 'negative_time'):
            mb = self.manifest('b', self.b)
            pred = json.loads(mb.read_text())['artifacts']['predictions']
            jp = json.loads(mb.read_text())['artifacts']['journal']
            rows = [json.loads(s) for s in (self.root / jp).read_text().splitlines()]
            if mode == 'duplicate_prediction':
                pr = [json.loads(s) for s in (self.root / pred).read_text().splitlines()]
                self.write(pred, pr + [pr[0]], True)
            elif mode == 'duplicate_terminal':
                self.write(jp, rows + [rows[-1]], True)
            elif mode == 'missing_terminal':
                self.write(jp, rows[:-1], True)
            elif mode == 'parity':
                rows[-1]['row']['state_hash'] = 'different'
                self.write(jp, rows, True)
            else:
                rows[-1]['seconds'] = -1
                self.write(jp, rows, True)
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.run_analysis(b_manifest=mb)

    def test_compatibility_differences_are_reported_not_hidden_by_good_scores(self):
        ma, mb = self.manifest('a', self.a), self.manifest('b', self.b)
        data = json.loads(mb.read_text())
        data['metadata']['source'] = 'source2'
        data['metadata']['training_seeds'] = [29, 30]
        self.write(mb.name, data)
        self.write('b-asr.json', {'repo': 'asr7244', 'num_beams': 5})
        result, _ = self.run_analysis(a_manifest=ma, b_manifest=mb)
        self.assertEqual(result['compatibility']['status'], 'DIFFERENT')
        self.assertEqual(result['compatibility']['checks']['source']['status'], 'DIFFERENT')
        self.assertEqual(result['compatibility']['checks']['asr_config']['status'], 'DIFFERENT')
        self.assertEqual(result['full']['samples'], 3)

    def test_misleading_top_level_counts_rejected(self):
        data = json.loads(self.b.read_text())
        data['scored'] = 2
        self.write(self.b.name, data)
        with self.assertRaises(ValueError):
            self.run_analysis()

    def test_cli_writes_report_and_never_overwrites_output(self):
        out = self.root / 'new'
        args = ['--a', str(self.a), '--b', str(self.b), '--expected-ids', str(self.expected),
                '--expected-count', '3', '--out', str(out), '--samples', '100', '--label', 'NOT_FTD fixture']
        self.assertEqual(workflow.main(args), 0)
        result = json.loads((out / 'result.json').read_text(encoding='utf-8'))
        self.assertEqual(result['label'], 'NOT_FTD fixture')
        text = (out / 'report.md').read_text(encoding='utf-8')
        self.assertIn('UNRESOLVED_OWNER_PRIMARY', text)
        self.assertIn('UNKNOWN', text)
        with self.assertRaises(FileExistsError):
            workflow.main(args)

    def test_changed_input_fails_instead_of_publishing_mixed_snapshot(self):
        original = workflow.compare
        def changing_compare(*args, **kwargs):
            self.evaluation('b.json', [1, 1, 1])
            return original(*args, **kwargs)
        with patch.object(workflow, 'compare', side_effect=changing_compare), self.assertRaisesRegex(ValueError, 'input changed'):
            self.run_analysis()

    def test_empty_metadata_never_claims_matched_source_or_seeds(self):
        ma, mb = self.manifest('a', self.a), self.manifest('b', self.b)
        for path in (ma, mb):
            data = json.loads(path.read_text())
            data['metadata'].update(source='', training_seeds=[])
            self.write(path.name, data)
        result, _ = self.run_analysis(a_manifest=ma, b_manifest=mb)
        self.assertEqual(result['compatibility']['status'], 'INCOMPLETE')
        self.assertEqual(result['compatibility']['checks']['source']['status'], 'UNKNOWN')
        self.assertEqual(result['compatibility']['checks']['training_seeds']['status'], 'UNKNOWN')

    def test_empty_configs_are_missing_evidence_not_compatibility(self):
        ma, mb = self.manifest('a', self.a), self.manifest('b', self.b)
        for run in ('a', 'b'):
            self.write(run + '-asr.json', {})
            self.write(run + '-llm.json', {})
        result, _ = self.run_analysis(a_manifest=ma, b_manifest=mb)
        self.assertEqual(result['compatibility']['status'], 'INCOMPLETE')
        self.assertEqual(result['compatibility']['checks']['asr_config']['status'], 'UNKNOWN')
        self.assertEqual(result['compatibility']['checks']['llm_config']['status'], 'UNKNOWN')

    def test_terminal_embedded_wrong_id_is_not_accepted(self):
        mb = self.manifest('b', self.b)
        name = json.loads(mb.read_text())['artifacts']['journal']
        rows = [json.loads(s) for s in (self.root / name).read_text().splitlines()]
        rows[-1]['row']['id'] = 'wrong'
        self.write(name, rows, True)
        with self.assertRaisesRegex(ValueError, 'embedded.*ID'):
            self.run_analysis(b_manifest=mb)

    def test_error_partial_is_a_terminal_outcome_not_a_success(self):
        mb = self.manifest('b', self.b)
        name = json.loads(mb.read_text())['artifacts']['journal']
        rows = [json.loads(s) for s in (self.root / name).read_text().splitlines()]
        rows[-1].update(event='error', status='error', partial=rows[-1].pop('row'))
        self.write(name, rows, True)
        result, _ = self.run_analysis(b_manifest=mb)
        self.assertEqual(result['runs']['b']['journal']['statuses'], {'ok': 2, 'error': 1})
        self.assertTrue(result['runs']['b']['journal']['prediction_parity'])

    def test_example_analysis_is_scoped_heuristic_and_keeps_unknown_causes(self):
        from tests.helpers import catalog_fixture
        records = self.write('records.jsonl', [{'id': i, 'label': {'tool_calls': [
            {'name': 'lamp.list', 'arguments': {}}]}} for i in self.ids], True)
        catalog = self.write('catalog.json', catalog_fixture())
        mb = self.manifest('b', self.b)
        # A non-perfect state match must not be called a proven read-only failure.
        raw = json.loads(self.b.read_text())
        raw['per_sample'][-1]['hash_match'] = True
        self.write(self.b.name, raw)
        mb = self.manifest('b', self.b)
        result, examples = self.run_analysis(b_manifest=mb, records=records, catalog=catalog, evidence_scope='development')
        self.assertEqual(len(examples), 2)
        self.assertTrue(all(x['cause'] == 'UNKNOWN' for x in examples))
        self.assertIn('unproven', examples[-1]['heuristic_categories'][1])
        self.assertIn('unknown:', examples[0]['heuristic_categories'][0])
        self.assertEqual(result['diagnostics']['scope'], 'development')
        with self.assertRaises(ValueError):
            self.run_analysis(records=records, catalog=catalog)
        self.write('ids.json', ['public_1', 'public_2', 'public_3'])
        self.ids = ['public_1', 'public_2', 'public_3']
        self.evaluation('a.json', [0, .5, 1])
        self.evaluation('b.json', [.5, .5, .5])
        with self.assertRaisesRegex(ValueError, 'authorized train/development'):
            self.run_analysis(records=records, catalog=catalog, evidence_scope='development')

    def test_example_output_requires_ignored_destination(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            workflow.main(['--a', str(self.a), '--b', str(self.b), '--expected-ids', str(self.expected),
                           '--out', str(self.root / 'unsafe-output'), '--records', str(self.a)])


if __name__ == '__main__':
    unittest.main()
