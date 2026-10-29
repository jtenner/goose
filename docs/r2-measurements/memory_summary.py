"""Describe peak process RSS from the same retained paired samples."""
import json
import math
import statistics

from build_pair import ROOT
from lane import analyze


out = {}
for item in json.loads((ROOT / 'manifest.json').read_text()):
    r = ROOT / item['id']
    result = json.loads((r / 'result.json').read_text())
    plan = json.loads((r / 'plan.json').read_text())
    rows = [json.loads(x) for x in (r / 'raw.jsonl').read_text().splitlines()]
    samples = {x['id']: x for x in rows}
    builds = json.loads((r / 'builds.json').read_text())
    record = {'compiler_file_bytes': {s: builds[s]['binary_bytes'] for s in ['A', 'B']}, 'observed_peak_rss_kib': {s: [min(x['peak_rss_kib'] for x in rows if x['side'] == s), max(x['peak_rss_kib'] for x in rows if x['side'] == s)] for s in ['A', 'B']}, 'ranked_memory_estimate': False}
    if not result.get('noise_park'):
        blocks = [json.loads(x) for x in (r / 'blocks.jsonl').read_text().splitlines()]
        accepted = {c['name']: [] for c in plan['cells']}
        cells = {}
        for block in blocks:
            if not block['accepted'] or not block['phase'].startswith('round'):
                continue
            br = [samples[x] for x in block['sample_ids']]
            a = [x['peak_rss_kib'] for x in br if x['side'] == 'A']
            b = [x['peak_rss_kib'] for x in br if x['side'] == 'B']
            accepted[block['cell']].append({'ratio': math.sqrt(b[0] * b[1] / (a[0] * a[1])), 'controls': block['controls']})
        stats = analyze(accepted, plan.get('primary_cells'))
        for c in plan['cells']:
            ids = [i for block in blocks if block['accepted'] and block['phase'].startswith('round') and block['cell'] == c['name'] for i in block['sample_ids']]
            cells[c['name']] = {'primary': c['primary'], 'median_peak_rss_kib': {s: statistics.median(samples[i]['peak_rss_kib'] for i in ids if samples[i]['side'] == s) for s in ['A', 'B']}, 'paired_ratio': stats['cells'][c['name']]['ratio'], 'ci95': stats['cells'][c['name']]['ci95']}
        record.update(ranked_memory_estimate=True, paired_ratio=stats['ratio'], ci95=stats['ci95'], cells=cells)
    else:
        record['limit'] = 'Control replacement limit exhausted. No memory ratio is ranked from partial blocks.'
    out[item['id']] = record
    print(item['id'], 'memory summary complete', flush=True)

data = {'method': 'Same accepted timing blocks; paired geometric RSS ratios; 20,000 within-cell paired block bootstrap resamples and equal-weight primary-cell aggregate, seed 20261029. Memory does not change the runtime verdict.', 'limits': 'wait4 peak RSS is process peak memory, not allocation count or retained heap. RSS is page-quantized and includes process startup, source input size, parsing, and compilation. Observed ranges include qualification and warmups. No partial-block ratio is ranked for a noise park.', 'items': out}
(ROOT / 'memory-summary.json').write_text(json.dumps(data, indent=2) + '\n')
