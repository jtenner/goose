"""Park a measured but unstable item without ranking partial blocks."""
import json
import sys
import datetime
from pathlib import Path
from build_pair import ROOT, sha
from close_item import save, source_audit, render, checkpoint_cleanup

item=sys.argv[1]
r=ROOT/item
stop=json.loads((r/'stop-measure.json').read_text())
assert 'Too few stable' in stop['cause'] and stop['owned_sample_processes']==0
plan=json.loads((r/'plan.json').read_text())
builds=json.loads((r/'builds.json').read_text())
rows=[json.loads(x) for x in (r/'raw.jsonl').read_text().splitlines()]
blocks=[json.loads(x) for x in (r/'blocks.jsonl').read_text().splitlines()]
assert blocks and all(x['output_valid'] and x['exit_status']==0 and x['start_tctl_millicelsius']<=60000 for x in rows)
summary={}
for cell in plan['cells']:
    assert sha(cell['source'])==plan['input_sha256'][cell['name']]
    b=[x for x in blocks if x['cell']==cell['name']]
    assert [x['order'] for x in b]==['ABBA' if i%2==0 else 'BAAB' for i in range(len(b))]
    for x in b:
        assert x['accepted']==all(.90<=c<=1.10 for c in x['controls'])
    measured=[x for x in b if x['phase'].startswith('round')]
    summary[cell['name']]={'attempts':len(measured),'accepted':sum(x['accepted'] for x in measured),'rejected':sum(not x['accepted'] for x in measured),'paired_ratios':[x['ratio'] for x in measured],'controls':[x['controls'] for x in measured],'ranked':False}
audit={side:source_audit(b) for side,b in builds.items()}
assert all(not x['mismatches'] and x['binary_hash_matches'] for x in audit.values())
audit.update(source_and_binary_verified=True,all_recorded_starts_at_or_below_60=True,ranked=False,reason=stop['cause'],samples=len(rows),cells=summary)
save(r/'audit.json',audit)
result={'verdict':'NEUTRAL','noise_park':True,'ratio':None,'ci95':None,'cells':summary,'early_stop':False,'limit':'Control replacement limit exhausted; partial pairs are not ranked.','finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'stop':stop}
save(r/'result.json',result)
lines=[f'# {item} control-noise park','',
       'NEUTRAL is an unproven noise park. No ranked fix ratio or confidence interval is available. The fixed control gate exhausted its replacement allowance. No loss or gain is inferred from partial blocks. No additional rounds or tuning runs were used to seek a different result.','',
       'Both exact builds passed. Qualification checks returned the expected output. Source and binary hashes passed the final audit. This stop is from the predefined control gate, not the round-one early-loss rule.','',
       '| Cell | Measured attempts | Accepted | Rejected | Ranked |','| --- | ---: | ---: | ---: | --- |']
for name,c in summary.items():
    lines.append(f'| {name} | {c["attempts"]} | {c["accepted"]} | {c["rejected"]} | no |')
temps=[x['start_tctl_millicelsius']/1000 for x in rows]
lines+=['',f'Recorded sample starts, including qualification and warmups: {min(temps):.3f} to {max(temps):.3f} C. All child checks returned status 0 and expected stdout. Each raw pair, control, rejection, process peak RSS, CPU time, and thermal trace is retained.','']
for side in ['A','B']:
    rss=[x['peak_rss_kib'] for x in rows if x['side']==side]
    lines.append(f'{side}: compiler {builds[side]["binary_bytes"]} bytes; observed process peak RSS {min(rss)} to {max(rss)} KiB. These are diagnostic observed ranges, not a ranked memory comparison.')
lines+=['','Limits: only the listed partial blocks and warmups completed. Remaining cells and rounds have no ranked result. Allocation counts, editor analysis, and generated-program runtime are unmeasured. Commands, input hashes, frozen harness, and protocol are in [plan.json](plan.json); exact heads and binary hashes are in [builds.json](builds.json); source checks and exact partial ratios and controls are in [audit.json](audit.json).','','Landing recommendation: park as unproven.']
(r/'measurement.md').write_text('\n'.join(lines)+'\n')
render()
checkpoint_cleanup(item,r,result,builds)
