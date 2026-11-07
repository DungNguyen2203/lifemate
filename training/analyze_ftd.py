"""Local orchestration of existing paired scores; never executes models, SDK or a scorer.

See report17 for the receipt schema and a full453 command. Missing provenance does not
block descriptive statistics, but is never treated as completion or causal evidence.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from training.compare_runs import _validate_ids, _validate_pair, compare, load_scores
from lifemate.repro_check import _outcome


def safe_path(path):
    path = Path(path).resolve()
    if any(p.lower().endswith('_environment') for p in path.parts):
        raise ValueError('environment contents are outside the analysis scope')
    return path


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class Inputs:
    """Hash every supplied input and reject changes observed during the analysis."""
    def __init__(self):
        self.receipts = {}

    def read(self, path, *, jsonl=False):
        path = safe_path(path)
        before = path.stat()
        raw = path.read_bytes()
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError(f'input changed while reading: {path}')
        receipt = {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw),
                   'mtime_utc': datetime.fromtimestamp(after.st_mtime, timezone.utc).isoformat(),
                   'observed_at': utc_now()}
        previous = self.receipts.get(str(path))
        if previous and previous['sha256'] != receipt['sha256']:
            raise ValueError(f'input changed during analysis: {path}')
        self.receipts[str(path)] = receipt
        text = raw.decode('utf-8-sig')
        return [json.loads(s) for s in text.splitlines() if s.strip()] if jsonl else json.loads(text)

    def verify(self):
        for name, receipt in self.receipts.items():
            if hashlib.sha256(Path(name).read_bytes()).hexdigest() != receipt['sha256']:
                raise ValueError(f'input changed during analysis: {name}')


def indexed(rows, expected, name):
    ids = _validate_ids([r['id'] for r in rows])
    if set(ids) != set(expected):
        raise ValueError(f'{name}: IDs differ from full manifest')
    return dict(zip(ids, rows))


def audit_run(evaluation, manifest, expected, inputs):
    raw = inputs.read(evaluation)
    scores = load_scores(safe_path(evaluation))  # existing validation, no rescore
    indexed(raw['per_sample'], expected, 'evaluation')
    for field in ('samples', 'scored'):
        if field in raw and (type(raw[field]) is not int or raw[field] != len(expected)):
            raise ValueError(f'evaluation {field} does not match scored rows')
    receipt = inputs.read(manifest) if manifest else {}
    artifacts = receipt.get('artifacts', {})
    unknown = set(artifacts) - {'predictions', 'journal', 'asr_config', 'llm_config'}
    if unknown:
        raise ValueError(f'unknown artifact roles: {sorted(unknown)}')
    loaded = {}
    for role, name in artifacts.items():
        path = safe_path(Path(manifest).parent / name)
        loaded[role] = inputs.read(path, jsonl=role in ('predictions', 'journal'))
        pinned = receipt.get('sha256', {}).get(role)
        if pinned and pinned != inputs.receipts[str(path)]['sha256']:
            raise ValueError(f'{role} checksum differs from receipt')
    preds = indexed(loaded['predictions'], expected, 'predictions') if 'predictions' in loaded else {}
    for row in preds.values():
        if not isinstance(row.get('tool_calls'), list) or not isinstance(row.get('state_hash'), str):
            raise ValueError('predictions need tool_calls and state_hash')
    journal_summary, terminal = {'status': 'MISSING'}, {}
    if 'journal' in loaded:
        rows = loaded['journal']
        if not rows or not isinstance(rows[0].get('fingerprint'), str) or not rows[0]['fingerprint']:
            raise ValueError('journal missing fingerprint header')
        started, finished = [], []
        seen = set()
        for row in rows[1:]:
            event = row.get('event')
            if event == 'started':
                started.append(row)
                seen.add(row['id'])
            elif event in ('ok', 'error', 'timeout'):
                if row['id'] not in seen or row.get('status') != event:
                    raise ValueError('journal terminal without matching start/status')
                actual = row.get('row') or row.get('partial') or {}
                if actual.get('id', row['id']) != row['id']:
                    raise ValueError('journal embedded row ID differs from terminal ID')
                seconds = row.get('seconds')
                if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds < 0:
                    raise ValueError('invalid journal duration')
                finished.append(row)
            else:
                raise ValueError('unknown journal event')
        indexed(started, expected, 'journal starts')
        terminal = indexed(finished, expected, 'journal terminals')
        for i, prediction in preds.items():
            actual = _outcome(terminal[i])
            if any(prediction[k] != actual[k] for k in ('tool_calls', 'state_hash')):
                raise ValueError('predictions/journal calls or hash differ')
        durations = sorted(r['seconds'] for r in finished)
        journal_summary = {'status': 'ALL_TERMINAL', 'terminal_rows': len(terminal),
                           'prediction_parity': True if preds else 'UNKNOWN',
                           'statuses': dict(Counter(r['status'] for r in finished)),
                           'max_seconds': durations[-1], 'over30': sum(x > 30 for x in durations),
                           'fingerprint': rows[0]['fingerprint'],
                           'fingerprint_note': 'Composite identity; differences do not identify a source change.'}
    completion = receipt.get('completion') or {}
    completion_result = {'status': 'UNKNOWN', 'reason': 'No pinned completion evidence; file existence is insufficient.'}
    if completion:
        if completion.get('status') not in ('completed', 'pending', 'running', 'failed'):
            raise ValueError('invalid completion status')
        if not completion.get('evidence') or not completion.get('observed_at'):
            raise ValueError('completion needs evidence and observed_at')
        if datetime.fromisoformat(completion['observed_at'].replace('Z', '+00:00')).tzinfo is None:
            raise ValueError('completion timestamp needs timezone')
        if completion.get('eval_sha256') != inputs.receipts[str(safe_path(evaluation))]['sha256']:
            raise ValueError('completion checksum does not identify this evaluation')
        completion_result = {**completion, 'status': 'REPORTED_COMPLETE' if completion['status'] == 'completed' else 'NOT_COMPLETE'}
    metadata = receipt.get('metadata') or {}
    summary = {'completion': completion_result, 'journal': journal_summary,
               'predictions': 'VALID_IDS' if preds else 'MISSING', 'metadata': metadata,
               'configs': {k: loaded.get(k) for k in ('asr_config', 'llm_config')}}
    return scores, summary, {'eval': {r['id']: r for r in raw['per_sample']}, 'predictions': preds, 'journal': terminal}


def compatibility(a, b):
    checks = {}
    for field in ('source', 'evaluator', 'sdk', 'training_seeds', 'recipe'):
        av, bv = a['metadata'].get(field), b['metadata'].get(field)
        known = bool(av) and bool(bv) and bool(a['metadata'].get('evidence')) and bool(b['metadata'].get('evidence'))
        checks[field] = {'status': ('MATCH_REPORTED' if av == bv else 'DIFFERENT') if known else 'UNKNOWN', 'a': av, 'b': bv}
    for field in ('asr_config', 'llm_config'):
        av, bv = a['configs'][field], b['configs'][field]
        if av is None or bv is None or av == {} or bv == {}:
            checks[field] = {'status': 'UNKNOWN'}
            continue
        if not isinstance(av, dict) or not isinstance(bv, dict):
            raise ValueError('configs must be JSON objects')
        diff = {k: {'a': av.get(k), 'b': bv.get(k)} for k in sorted(av.keys() | bv.keys()) if av.get(k) != bv.get(k)}
        # Model location changes are expected for a student comparison; retain them as provenance.
        model = diff.pop('repo', None) if field == 'llm_config' else None
        checks[field] = {'status': 'DIFFERENT' if diff else 'MATCH_CONFIG', 'differences': diff}
        if model:
            checks[field]['model_location_difference'] = model
    states = [v['status'] for v in checks.values()]
    return {'status': 'DIFFERENT' if 'DIFFERENT' in states else 'INCOMPLETE' if 'UNKNOWN' in states else 'MATCH_REPORTED',
            'checks': checks,
            'interpretation': 'Config equality and reported metadata do not certify model bytes, effective runtime overrides, lineage or isolated synthetic causality.'}


def example_diagnostics(a, b, details_a, details_b, records, catalog, scope, inputs):
    if scope not in ('train', 'development') or any(not i.startswith('train_') for i in a):
        raise ValueError('example analysis requires authorized train/development IDs')
    from training.postopd_audit import failure_class
    from lifemate.evaluation import fuzzy_fields
    rows = inputs.read(records, jsonl=True)
    _validate_ids([r['id'] for r in rows])
    byid = {r['id']: r for r in rows}
    if not set(a) <= byid.keys():
        raise ValueError('records missing evaluation IDs')
    cat = inputs.read(catalog)
    tools = [t for app in cat['apps'] for t in app['tools']]
    kinds = {t['name']: t['kind'] for t in tools}
    props = {t['name']: t['parameters'].get('properties', {}) for t in tools}
    fuzzy = fuzzy_fields(cat)
    examples, counts = [], {'improved': Counter(), 'regressed': Counter()}
    for i in sorted(a):
        if a[i] == b[i]:
            continue
        direction = 'improved' if b[i] > a[i] else 'regressed'
        categories = []
        for score, detail in ((a[i], details_a), (b[i], details_b)):
            pred, ev = detail['predictions'].get(i), detail['eval'][i]
            kind = 'unknown: missing predictions or hash_match'
            if score == 1:
                kind = 'full score'
            elif pred is not None and type(ev.get('hash_match')) is bool:
                kind = failure_class(byid[i]['label']['tool_calls'], pred['tool_calls'], ev['hash_match'], kinds, fuzzy, props)
                if ev['hash_match'] and byid[i]['label']['tool_calls']:
                    kind = 'state correct, calls differ (read-only cause unproven)'
            categories.append(kind)
        counts[direction][categories[0] + ' -> ' + categories[1]] += 1
        examples.append({'id': i, 'direction': direction, 'a': a[i], 'b': b[i], 'delta': b[i] - a[i],
                         'heuristic_categories': categories, 'cause': 'UNKNOWN',
                         'observation_use': 'UNKNOWN: not inferred from call mismatches'})
    return examples, {'scope': scope, 'heuristic_transitions': {k: dict(v) for k, v in counts.items()},
                      'limitations': 'Descriptive, dependent on supplied gold/catalog. Unknown causal attribution; no SDK replay. No sum of overlapping categories or recoverable-score claim.'}


def analyze(a, b, expected_ids, *, a_manifest=None, b_manifest=None, subsets=(), expected_count=453,
            samples=10_000, seed=20261029, label='FTD developmental comparison',
            records=None, catalog=None, evidence_scope=None):
    inputs = Inputs()
    expected = inputs.read(expected_ids)
    expected = _validate_ids(expected['dev'] if isinstance(expected, dict) else expected)
    if len(expected) != expected_count:
        raise ValueError(f'expected full manifest must contain {expected_count} IDs')
    sa, ra, da = audit_run(a, a_manifest, expected, inputs)
    sb, rb, db = audit_run(b, b_manifest, expected, inputs)
    _validate_pair(sa, sb)  # before any subset; never take an intersection
    full = compare(sa, sb, samples=samples, seed=seed)
    groups = {}
    for path in subsets:
        sub = inputs.read(path)
        name = sub.get('name')
        if not isinstance(name, str) or not name.strip() or name in groups or name == 'full':
            raise ValueError('subset names must be nonempty and unique (full is reserved)')
        ids = _validate_ids(sub['ids'])
        if not set(ids) <= set(expected):
            raise ValueError('requested subset has missing IDs')
        groups[name] = {'exposure': sub.get('exposure', 'UNKNOWN'), 'evidence': sub.get('evidence'),
                        'comparison': compare({i: sa[i] for i in ids}, {i: sb[i] for i in ids}, samples=samples, seed=seed)}
    compat = compatibility(ra, rb)
    screens = {name: x['delta_x100'] >= 2 and x['p_delta_gt_0'] >= .8
               for name, x in [('full', full), *((k, v['comparison']) for k, v in groups.items())]}
    examples, diagnostics = [], {'status': 'NOT_REQUESTED'}
    if records or catalog or evidence_scope:
        if not all((records, catalog, evidence_scope)):
            raise ValueError('examples require records, catalog and explicit evidence scope')
        examples, diagnostics = example_diagnostics(sa, sb, da, db, records, catalog, evidence_scope, inputs)
    inputs.verify()
    tooling_paths = [Path(__file__), Path(__file__).with_name('compare_runs.py'),
                     Path(__file__).with_name('postopd_audit.py'),
                     Path(__file__).resolve().parents[1] / 'src/lifemate/repro_check.py']
    result = {'label': label, 'generated_at': utc_now(), 'data_validity': 'VALID_FULL_IDS_AND_SCORES',
              'tooling': {'python': sys.version, 'sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in tooling_paths}},
              'full_exposure': 'DEVELOPMENT_USED_OR_UNVERIFIED', 'full': full, 'subsets': groups,
              'bootstrap': {'samples': samples, 'seed': seed, 'ci': .90, 'implementation': 'training.compare_runs.compare'},
              'runs': {'a': ra, 'b': rb}, 'compatibility': compat, 'diagnostics': diagnostics,
              'developmental_gain': {'delta_x100': full['delta_x100'], 'interpretation': 'Descriptive paired proxy comparison; not an official/public score or isolated causal effect.'},
              'gate': {'status': 'UNRESOLVED_OWNER_PRIMARY', 'thresholds': {'delta_x100': 2, 'p_delta_gt_0': .8},
                       'numerical_screens_only': screens,
                       'reason': 'Owner must resolve full453 versus t120 using pre-result evidence; no favorable primary is selected by this tool.'},
              'inputs': inputs.receipts,
              'stability': 'Input hashes unchanged during this analysis; not proof that a producer finished.'}
    return result, examples


def markdown(result):
    lines = [f"# {result['label']}", '', f"Observed UTC: {result['generated_at']}", '',
             f"Data: {result['data_validity']}. Full exposure: {result['full_exposure']}.",
             f"Completion A/B: {result['runs']['a']['completion']['status']} / {result['runs']['b']['completion']['status']}.",
             f"Compatibility: {result['compatibility']['status']}. Gate: {result['gate']['status']}.", '',
             '| Group | Exposure | N | A | B | Delta | CI90 | P(delta>0) | W/L/T |',
             '|---|---|---:|---:|---:|---:|---|---:|---|']
    groups = [('full', result['full_exposure'], result['full'])] + [
        (k, v['exposure'], v['comparison']) for k, v in result['subsets'].items()]
    for name, exposure, c in groups:
        lines.append(f"| {name} | {exposure} | {c['samples']} | {c['a_x100']} | {c['b_x100']} | {c['delta_x100']} | {c['ci90_x100']} | {c['p_delta_gt_0']} | {c['wins']}/{c['losses']}/{c['ties']} |")
    lines += ['', 'Compatibility checks:']
    lines += [f"- {k}: {v['status']}" for k, v in result['compatibility']['checks'].items()]
    lines += ['', result['compatibility']['interpretation'], result['gate']['reason'],
              'Numerical screens (not gate decisions): ' + json.dumps(result['gate']['numerical_screens_only']),
              '', result['developmental_gain']['interpretation'], result['stability'],
              'Subset/exposure claims are supplied metadata, not independently verified clean holdouts.',
              'Input checksums, timestamps, provenance, config differences and diagnostics: result.json.', '']
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--a', type=Path, required=True, help='baseline eval.json')
    parser.add_argument('--b', type=Path, required=True, help='candidate eval.json')
    parser.add_argument('--a-manifest', type=Path)
    parser.add_argument('--b-manifest', type=Path)
    parser.add_argument('--expected-ids', type=Path, required=True, help='full JSON ID array or split.json dev list')
    parser.add_argument('--expected-count', type=int, default=453)
    parser.add_argument('--subset', type=Path, action='append', default=[], help='JSON object: name, ids, exposure, evidence')
    parser.add_argument('--samples', type=int, default=10_000)
    parser.add_argument('--seed', type=int, default=20261029)
    parser.add_argument('--label', default='FTD developmental comparison')
    parser.add_argument('--records', type=Path, help='authorized train-format records for example analysis')
    parser.add_argument('--catalog', type=Path)
    parser.add_argument('--evidence-scope', choices=('train', 'development'))
    parser.add_argument('--out', type=Path, required=True, help='new output directory; never overwrite')
    args = parser.parse_args(argv)
    out = safe_path(args.out)
    if out.exists():
        raise FileExistsError(out)
    if args.records or args.catalog or args.evidence_scope:
        repo = Path(__file__).resolve().parents[1]
        if not out.is_relative_to(repo) or subprocess.run(
                ['git', 'check-ignore', '-q', str(out / 'examples.jsonl')], cwd=repo).returncode != 0:
            parser.error('row-level example output must be in an ignored directory in this repository')
    result, examples = analyze(args.a, args.b, args.expected_ids, a_manifest=args.a_manifest,
                               b_manifest=args.b_manifest, subsets=args.subset, expected_count=args.expected_count,
                               samples=args.samples, seed=args.seed, label=args.label,
                               records=args.records, catalog=args.catalog, evidence_scope=args.evidence_scope)
    out.mkdir(parents=True, exist_ok=False)
    (out / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    (out / 'report.md').write_text(markdown(result), encoding='utf-8')
    if args.records:
        (out / 'examples.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False, allow_nan=False) + '\n' for r in examples), encoding='utf-8')
    print(json.dumps({'out': str(out), 'full': result['full'], 'gate': result['gate']['status']}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
