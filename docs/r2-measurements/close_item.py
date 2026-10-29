"""Audit completed evidence, write a report, checkpoint, then remove owned scratch."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import datetime

from build_pair import ROOT, REPO, SCRATCH, sha


def save(path, obj):
    path.write_text(json.dumps(obj,indent=2)+'\n')


def source_audit(build):
    listing = subprocess.check_output(['git','ls-tree','-r',build['commit'],'--','src','third_party','cmake','CMakeLists.txt'],cwd=REPO,text=True)
    count=0
    failures=[]
    for line in listing.splitlines():
        meta,path=line.split('\t',1)
        mode,kind,blob=meta.split()
        if kind!='blob':
            continue
        p=Path(build['source'])/path
        data=p.read_bytes()
        actual=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        count+=1
        if actual!=blob:
            failures.append(path)
    return {'commit':build['commit'],'checked_files':count,'mismatches':failures,'binary_hash_matches':sha(build['binary'])==build['binary_sha256']}


def render():
    manifest=json.loads((ROOT/'manifest.json').read_text())
    limits={
        'R5':'O0 JIT common ABI paths; mixed external ABI cost unmeasured.',
        'R9':'O0 JIT, u32 fixed pool links and null self links; other layouts unmeasured.',
        'R11':'Compiler checks; editor and allocation counts unmeasured.',
        'R12':'Alias chains 2/16/32 and conditional activation; editor/allocations unmeasured.',
        'R7':'Accepted breaks; baseline-rejected return forms excluded.',
        'R6':'Compiler checks; editor and allocation counts unmeasured.',
        'R3':'Read-only block bindings; variant/editor paths unmeasured.',
        'R4':'Accepted block joins; baseline-rejected generic forms excluded.',
        'R1':'1/16/64/256 locals; global/kill/editor paths unmeasured.',
        'R2':'1/64 locals; globals and holder kills unmeasured.',
        'R10':'First operations at 1/16/64 locals; globals/kills unmeasured.',
        'R8':'Accepted numeric joins; baseline-rejected forms excluded.'
    }
    lines=['# Goose R2 measurements','',
           'Ratio is candidate / baseline. Less than 1 is faster. Only complete stable pairs have a ranked estimate. NEUTRAL with no ratio or CI is a measured control-noise park, not an estimate of zero effect. An empty verdict means unmeasured. Neutral or noisy results park as unproven. Losses park. A gain is only ready for owner review; this task lands and pushes nothing.','',
           'Source handoff: `9f5c5c89cf24793ae76ba5e082432a3da304fe84:docs/goose-r2-fix-wave.md`. All exact heads and baseline ancestry were checked. Baseline A is `3ef85aa33971632971c80665f4b3dca7d4131dbc`; B is `67ad0726167292029f3dce9c28e370db48e625cc`. Builds are separate archives of each exact commit, Clang 19.1.7, Release `-O2 -DNDEBUG`, no builtin packages, fixed version text `r2-measurement`. Build commands, cache, binary and archive hashes, sizes, and final source audits are in each record.','',
           'The user grants this work the single laptop lease. Local execution is in the Podman container on the Ryzen 7 8845HS laptop. k10temp Tctl is checked by device name and label before each sample. The start limit is 60 C, with up to 600 seconds of cooling. Processes run without suspension. CPU 2 is pinned; host settings are recorded in [environment.json](r2-measurements/environment.json). Allocation counts and hardware throttle counters are not available in this harness. Peak RSS is read by a small C parent with wait4, so a large Python parent does not impose its RSS floor.','',
           'Protocol: fresh processes; alternating ABBA/BAAB blocks; two accepted warmups and ten accepted measured blocks per round, at most three replacements; three rounds unless the user early-loss rule applies after round one. Each block has A second/first and B second/first controls; either ratio outside [0.90,1.10] rejects the block. A block ratio is sqrt(B1*B2/(A1*A2)). Cell points are exp(median(log(block ratio))). The primary aggregate is the equal-weight geometric mean of primary cell points. Paired bootstrap uses 20,000 within-cell block resamples and independent cell resamples for the aggregate, seed 20261029, percentile 95% intervals. Calibration is excluded. Each frozen plan gives exact commands and thresholds.','',
           'Lease and quiet-window evidence: [lease](r2-measurements/lease.json), [owner acknowledgements](r2-measurements/access/quiet-acks.json), [prior global ledger](r2-measurements/access/performance-lock-before.json), [retained block protocol](r2-measurements/access/retained-paired-protocol.md). SSH rejects the available key and Desktop Commander is offline; local sensor and project access are sufficient. R5 attempt 1 stopped at a start gate when new Doom builds appeared. That partial attempt has no complete round and is excluded from its restart. The Doom owner then held its task and both workers.','',
           '| ID | Branch | Full head | Baseline | State | Verdict | Paired ratio [95% CI] | Record | Limits | Landing recommendation |',
           '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    complete=0
    for item in manifest:
        p=ROOT/item['id']/'result.json'
        if p.exists() and (ROOT/item['id']/'audit.json').exists():
            r=json.loads(p.read_text());complete+=1
            item.update(status=('MEASURED_NOISE' if r.get('noise_park') else 'MEASURED'),verdict=r['verdict'],ratio=r['ratio'],ci=r['ci95'],limits=limits[item['id']])
            recommendation='Park as unproven.' if r['verdict']=='NEUTRAL' else ('Park the loss.' if r['verdict']=='LOSS' else 'Ready for owner review; no landing here.')
            ratio=(f'{r["ratio"]:.6f} [{r["ci95"][0]:.6f}, {r["ci95"][1]:.6f}]' if r['ratio'] is not None else 'unavailable: control gate')
            if r.get('noise_park'):
                item['limits']=r['limit']
            record=f'[record](r2-measurements/{item["id"]}/measurement.md)'
        else:
            recommendation='Wait for measurement.';ratio='unavailable';record=f'[source report](r2-measurements/{item["id"]}/fix-report.md)'
        lines.append(f'| {item["id"]} | `{item["branch"]}` | `{item["head"]}` | {"A" if item["baseline"].startswith("3ef") else "B"} | {item["status"]} | {item["verdict"] or ""} | {ratio} | {record} | {item.get("limits", "Not measured.")} | {recommendation} |')
    remaining = ' No items remain unattempted.' if complete == 12 else ' Remaining items have no performance verdict.'
    lines+=['',f'Audited dispositions: {complete}/12 (ranked results or noise parks).'+remaining+' Per-item reports state workload coverage, missing paths, runtime and memory results, binary size, control drift, rejections, thermal range, and cleanup evidence.']
    (REPO/'docs/goose-r2-measurements.md').write_text('\n'.join(lines)+'\n')
    save(ROOT/'manifest.json',manifest)


def main():
    item=sys.argv[1]; record=ROOT/item
    plan=json.loads((record/'plan.json').read_text())
    result=json.loads((record/'result.json').read_text())
    rows=[json.loads(x) for x in (record/'raw.jsonl').read_text().splitlines()]
    samples={r['id']:r for r in rows}
    blocks=[json.loads(x) for x in (record/'blocks.jsonl').read_text().splitlines()]
    expected_rounds=1 if result['early_stop'] else 3
    accepted=[]
    for cell in plan['cells']:
        cb=[b for b in blocks if b['cell']==cell['name']]
        assert [b['order'] for b in cb]==['ABBA' if i%2==0 else 'BAAB' for i in range(len(cb))]
        assert len([b for b in cb if b['phase']=='warmup' and b['accepted']])==2
        for round_ in range(1,expected_rounds+1):
            rb=[b for b in cb if b['phase']==f'round{round_}']
            assert len(rb)<=13 and sum(b['accepted'] for b in rb)==10
        assert sha(cell['source'])==plan['input_sha256'][cell['name']]
    for block in blocks:
        assert block['accepted']==all(.90<=v<=1.10 for v in block['controls'])
        for id_ in block['sample_ids']:
            row=samples[id_]
            assert row['output_valid'] and row['exit_status']==0 and row['start_tctl_millicelsius']<=60000
        if block['accepted'] and block['phase'].startswith('round'):
            accepted.extend(samples[id_] for id_ in block['sample_ids'])
    builds=json.loads((record/'builds.json').read_text())
    audit={side:source_audit(build) for side,build in builds.items()}
    assert all(not a['mismatches'] and a['binary_hash_matches'] for a in audit.values())
    audit.update(samples=len(samples),accepted_measured_samples=len(accepted),rejected_blocks=sum(not b['accepted'] for b in blocks),accepted_rounds=expected_rounds,all_recorded_starts_at_or_below_60=all(x['start_tctl_millicelsius']<=60000 for x in rows),source_and_binary_verified=True)
    save(record/'audit.json',audit)
    rss={s:[r['peak_rss_kib'] for r in accepted if r['side']==s] for s in ['A','B']}
    temp=[r['start_tctl_millicelsius']/1000 for r in accepted]
    controls=[c for b in blocks if b['accepted'] for c in b['controls']]
    roles={c['name']: ('primary' if c['primary'] else 'control') for c in plan['cells']}
    lines=[f'# {item} measurement','',f'{result["verdict"]}: candidate / baseline {result["ratio"]:.6f}, 95% paired bootstrap CI [{result["ci95"][0]:.6f}, {result["ci95"][1]:.6f}].','',
           'Exact builds and source checks: [builds.json](builds.json), [audit.json](audit.json). Frozen inputs, commands and protocol: [plan.json](plan.json). Raw samples, child streams, controls and thermal traces are retained beside this report. The source correction and its prior correctness limits are in [fix-report.md](fix-report.md).','',
           '| Workload | Role | Accepted blocks | Ratio | 95% CI |','| --- | --- | ---: | ---: | --- |']
    for name,c in result['cells'].items():
        lines.append(f'| {name} | {roles[name]} | {c["blocks"]} | {c["ratio"]:.6f} | [{c["ci95"][0]:.6f}, {c["ci95"][1]:.6f}] |')
    lines+=['',f'Accepted start Tctl: {min(temp):.3f} to {max(temp):.3f} C. Accepted control range, including warmups: {min(controls):.6f} to {max(controls):.6f}. Rejected blocks: {audit["rejected_blocks"]}. Early stop: {result["early_stop"]}.',
            '',f'Process peak RSS range: A {min(rss["A"])} to {max(rss["A"])} KiB; B {min(rss["B"])} to {max(rss["B"])} KiB. Compiler file size: A {builds["A"]["binary_bytes"]} bytes; B {builds["B"]["binary_bytes"]} bytes. ELF section sizes are in A-size.stdout and B-size.stdout. RSS is process peak memory, not allocation count or retained heap.','']
    if item=='R5':
        lines+=['Coverage: end-to-end O0 JIT compilation and successful execution for scalar, integer, float, nested integer, and fixed-array aggregate calls and returns. All runs print the checked checksum `true`. Mixed external ABI cases whose baseline output is wrong are excluded from timing; their performance is unmeasured. Register exhaustion, mixed callbacks, bitfields and unions retain the source report correctness evidence but have no new timing result. JIT native code size and allocation counts are not exposed by this harness. This common-path result does not prove a gain for the corrected ABI cases.','',
                'The first attempt was stopped before a sample when uncoordinated Doom builds appeared. Its partial blocks and setup failures are in attempt-1-contention and are not pooled. Prior short qualification trials and the reserved-name generator error are retained; no diagnostic exit is compared with successful work.','']
    else:
        lines+=['Limits: these synthetic compiler-path or JIT inputs cover the named cells, not all programs or every path in the correctness report. Newly accepted programs that the baseline rejects are excluded from performance comparisons. No allocation-count or native non-x86 result is claimed.','']
    lines += ['Measurement scope: ' + ('complete compiler check subprocesses; no generated-program runtime timing.' if all(c['flags']==['--check'] for c in plan['cells']) else 'complete O0 JIT subprocesses, including compilation and execution; no pass-only timing.'), '']
    lines.append('Landing recommendation: '+('park as unproven.' if result['verdict']=='NEUTRAL' else ('park the measured loss.' if result['verdict']=='LOSS' else 'ready for owner review; no landing in this task.')))
    (record/'measurement.md').write_text('\n'.join(lines)+'\n')
    render()
    checkpoint_cleanup(item,record,result,builds)


def checkpoint_cleanup(item,record,result,builds):
    index={str(p.relative_to(record)):sha(p) for p in record.rglob('*') if p.is_file() and p.name!='evidence-index.json' and not p.name.startswith('close.') and p.name!='cleanup.json'}
    save(record/'evidence-index.json',index)
    subprocess.run(['git','add','docs/goose-r2-measurements.md','docs/r2-measurements'],cwd=REPO,check=True)
    subprocess.run(['git','add','-f',str(record.relative_to(REPO))],cwd=REPO,check=True)
    subprocess.run(['git','commit','-q','-m',f'docs: record Goose {item} {result["verdict"]} measurement and raw evidence'],cwd=REPO,check=True)
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()
    # Inspect the retained blobs before deleting the only build directory.
    for path,digest in index.items():
        raw=subprocess.check_output(['git','show',f'{commit}:docs/r2-measurements/{item}/{path}'],cwd=REPO)
        assert hashlib.sha256(raw).hexdigest()==digest,path
    retained_refs={}
    for side,b in builds.items():
        retained_refs[side]=subprocess.check_output(['git','for-each-ref','--contains',b['commit'],'--format=%(refname)','refs/heads','refs/tags'],cwd=REPO,text=True).splitlines()
        assert retained_refs[side], 'source commit lacks a retained ref'
        assert subprocess.run(['git','cat-file','-e',b['commit']+'^{commit}'],cwd=REPO).returncode==0
    scratch=SCRATCH/item
    assert scratch.resolve().parent==SCRATCH.resolve()
    shutil.rmtree(scratch)
    save(record/'cleanup.json',{'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'evidence_commit':commit,'inspected_blob_count':len(index),'scratch_removed':str(scratch),'scratch_absent':not scratch.exists(),'source_commits_retained':[b['commit'] for b in builds.values()],'retained_refs':retained_refs})
    print(item,result['verdict'],result['ratio'],result['ci95'],'checkpoint',commit,'scratch removed',flush=True)


if __name__=='__main__':
    main()
