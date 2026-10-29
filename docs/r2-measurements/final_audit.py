"""Check retained measurement evidence after the serial lane has stopped."""
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess

from build_pair import ROOT, REPO, SCRATCH, sha
from lane import analyze


def read(path):
    return json.loads(path.read_text())


def jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


results = {}
manifest = read(ROOT / 'manifest.json')
for item in manifest:
    name = item['id']
    r = ROOT / name
    result = read(r / 'result.json')
    plan = read(r / 'plan.json')
    cleanup = read(r / 'cleanup.json')
    builds = read(r / 'builds.json')
    audit = read(r / 'audit.json')
    rows = jsonl(r / 'raw.jsonl')
    samples = {x['id']: x for x in rows}
    cells_by_source = {x['source']: x for x in plan['cells']}
    qualification_hashes = {}
    for path in (r / 'qualification-inputs').glob('attempt-*/*.goose'):
        qualification_hashes.setdefault(path.name, set()).add(sha(path))
    blocks = jsonl(r / 'blocks.jsonl')
    assert len(samples) == len(rows), name
    assert cleanup['scratch_absent'] and not (SCRATCH / name).exists(), name
    assert audit['source_and_binary_verified'], name
    assert builds['A']['commit'] == item['baseline'], name
    assert builds['B']['commit'] == item['head'], name
    assert subprocess.check_output(['git', 'rev-parse', item['branch']], cwd=REPO, text=True).strip() == item['head'], name
    subprocess.run(['git', 'merge-base', '--is-ancestor', item['baseline'], item['head']], cwd=REPO, check=True)
    for file, digest in plan.get('harness_sha256', {}).items():
        assert sha(r / 'harness' / file) == digest, (name, file)
    for file, digest in plan.get('dependency_sha256', {}).items():
        assert sha(r / 'inputs' / file) == digest, (name, file)
    for row in rows:
        assert row['output_valid'] and row['exit_status'] == 0, (name, row['id'])
        assert 0 < row['start_tctl_millicelsius'] <= 60000, (name, row['id'])
        prefix = r / 'samples' / row['id']
        for stream in ['stdout', 'stderr']:
            assert sha(prefix.with_suffix('.' + stream)) == row[stream + '_sha256'], (name, row['id'], stream)
        cell = cells_by_source[row['argv'][-1]]
        assert prefix.with_suffix('.stdout').read_text() == cell['expected_stdout'], (name, row['id'])
        if row['phase'] == 'qualification':
            assert row['source_sha256'] in qualification_hashes[Path(cell['source']).name], (name, row['id'])
        else:
            assert row['source_sha256'] == plan['input_sha256'][cell['name']], (name, row['id'])
        metrics = read(prefix.with_suffix('.metrics.json'))
        for key, value in metrics.items():
            assert row[key] == value, (name, row['id'], key)
        assert row['binary_sha256'] == builds[row['side']]['binary_sha256'], name
    accepted = {}
    for cell in plan['cells']:
        cb = [b for b in blocks if b['cell'] == cell['name']]
        assert [b['order'] for b in cb] == ['ABBA' if i % 2 == 0 else 'BAAB' for i in range(len(cb))], (name, cell['name'])
        accepted[cell['name']] = []
        for block in cb:
            br = [samples[i] for i in block['sample_ids']]
            assert ''.join(x['side'] for x in br) == block['order'], name
            assert all(x['phase'] == block['phase'] for x in br), name
            a = [x['wall_ns'] for x in br if x['side'] == 'A']
            b = [x['wall_ns'] for x in br if x['side'] == 'B']
            controls = [a[1] / a[0], b[1] / b[0]]
            assert controls == block['controls'], name
            assert math.isclose(math.sqrt(b[0] * b[1] / (a[0] * a[1])), block['ratio'], rel_tol=1e-14), name
            assert block['accepted'] == all(.90 <= x <= 1.10 for x in controls), name
            if block['accepted'] and block['phase'].startswith('round'):
                accepted[cell['name']].append(block)
        if not result.get('noise_park'):
            assert sum(x['accepted'] for x in cb if x['phase'] == 'warmup') == 2, name
            for round_ in range(1, (1 if result['early_stop'] else 3) + 1):
                rb = [x for x in cb if x['phase'] == f'round{round_}']
                assert len(rb) <= 13 and sum(x['accepted'] for x in rb) == 10, name
    if result.get('noise_park'):
        assert result['ratio'] is None and result['ci95'] is None, name
        assert 'Too few stable' in read(r / 'stop-measure.json')['cause'], name
        exhausted = any(len([x for x in blocks if x['cell'] == c['name'] and x['phase'] == f'round{round_}']) == 13 and sum(x['accepted'] for x in blocks if x['cell'] == c['name'] and x['phase'] == f'round{round_}') < 10 for c in plan['cells'] for round_ in range(1, 4))
        warmup_exhausted = any(len([x for x in blocks if x['cell'] == c['name'] and x['phase'] == 'warmup']) == 5 and sum(x['accepted'] for x in blocks if x['cell'] == c['name'] and x['phase'] == 'warmup') < 2 for c in plan['cells'])
        assert exhausted or warmup_exhausted, name
    else:
        recalculated = analyze(accepted, plan.get('primary_cells'))
        assert recalculated['ratio'] == result['ratio'] and recalculated['ci95'] == result['ci95'], name
        if result['early_stop']:
            primary = plan.get('primary_cells', list(accepted))
            ratios = [x['ratio'] for k, rows_ in accepted.items() if k in primary for x in rows_]
            controls = [c for rows_ in accepted.values() for x in rows_ for c in x['controls']]
            assert all(x > 1 for x in ratios) and statistics.median(ratios) > 1.10 and all(.95 <= c <= 1.05 for c in controls), name
        else:
            assert recalculated['verdict'] == result['verdict'], name
    index = read(r / 'evidence-index.json')
    for file, digest in index.items():
        assert sha(r / file) == digest, (name, file)
    commit = cleanup['evidence_commit']
    subprocess.run(['git', 'merge-base', '--is-ancestor', commit, 'HEAD'], cwd=REPO, check=True)
    # Read all retained blobs through one process. This verifies the checkpoint,
    # without making one Git process per sample stream.
    queries = ''.join(f'{commit}:docs/r2-measurements/{name}/{file}\n' for file in index)
    packed = subprocess.check_output(['git', 'cat-file', '--batch'], input=queries.encode(), cwd=REPO)
    pos = 0
    for file, digest in index.items():
        end = packed.index(b'\n', pos)
        header = packed[pos:end].split()
        assert len(header) == 3 and header[1] == b'blob', (name, file)
        size = int(header[2]); pos = end + 1
        assert hashlib.sha256(packed[pos:pos + size]).hexdigest() == digest, (name, file)
        pos += size + 1
    assert pos == len(packed), name
    retained_starts = []
    for file in r.rglob('*.json'):
        value = read(file)
        if isinstance(value, dict) and 'start_tctl_millicelsius' in value:
            retained_starts.append(value['start_tctl_millicelsius'])
    assert retained_starts and all(0 < t <= 60000 for t in retained_starts), name
    results[name] = {'verdict': result['verdict'], 'noise_park': result.get('noise_park', False), 'samples': len(rows), 'blocks': len(blocks), 'rejected_blocks': sum(not b['accepted'] for b in blocks), 'max_start_tctl_c': max(x['start_tctl_millicelsius'] for x in rows) / 1000, 'retained_sample_records_including_setup': len(retained_starts), 'max_retained_start_tctl_c': max(retained_starts) / 1000, 'checkpoint': commit, 'preserved_blobs': len(index), 'scratch_absent': True}
    print(name, 'PASS', results[name], flush=True)

(ROOT / 'final-audit.json').write_text(json.dumps({'all_passed': True, 'items': results}, indent=2) + '\n')
