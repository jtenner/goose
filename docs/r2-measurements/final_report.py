"""Add final audit, memory, and checkpoint records to the main report."""
import json
from pathlib import Path

from build_pair import ROOT, REPO
from close_item import render


render()
audit = json.loads((ROOT / 'final-audit.json').read_text())
memory = json.loads((ROOT / 'memory-summary.json').read_text())
assert audit['all_passed'] and len(audit['items']) == 12
lines = ['', '## Final audit and checkpoints', '',
         'All twelve items have a retained disposition. The final audit recalculates controls and paired ratios from raw subprocess times, checks every active child status and stream hash, checks thermal starts, verifies frozen input and harness hashes, repeats the ranked bootstrap calculation, and checks each indexed evidence blob in its checkpoint commit. Source and binary audits ran before scratch cleanup. All twelve scratch directories are absent. No fix was landed or pushed.', '',
         'The checkpoint below preserves the evidence before cleanup. The next checkpoint, or the final report commit, also preserves its cleanup record. Full audit results are in [final-audit.json](r2-measurements/final-audit.json).', '',
         '| ID | Evidence checkpoint | Recorded samples | Rejected blocks | Highest recorded start Tctl |',
         '| --- | --- | ---: | ---: | ---: |']
for name, a in audit['items'].items():
    lines.append(f'| {name} | `{a["checkpoint"]}` | {a["samples"]} | {a["rejected_blocks"]} | {a["max_start_tctl_c"]:.3f} C |')
lines += ['', '## Memory and compiler size', '',
          'A is baseline; B is candidate. Compiler file size is from the frozen build. ELF text, data, and BSS sizes are in each record. Peak RSS is process peak memory, including parsing and compilation. It is not an allocation count or retained heap measure. The paired memory estimate uses the same accepted timing blocks, primary-cell weights, and 20,000 paired bootstrap resamples as the runtime estimate. It does not change the runtime verdict. Noise parks have no ranked memory ratio. Raw ranges include qualification and warmups. Details and cell medians are in [memory-summary.json](r2-measurements/memory-summary.json).', '',
          '| ID | Compiler bytes A / B | Peak RSS KiB A range / B range | Paired RSS B/A [95% CI] |',
          '| --- | ---: | --- | --- |']
for name, m in memory['items'].items():
    sizes = m['compiler_file_bytes']; rss = m['observed_peak_rss_kib']
    estimate = f'{m["paired_ratio"]:.6f} [{m["ci95"][0]:.6f}, {m["ci95"][1]:.6f}]' if m['ranked_memory_estimate'] else 'unavailable: control gate'
    lines.append(f'| {name} | {sizes["A"]} / {sizes["B"]} | {rss["A"][0]} to {rss["A"][1]} / {rss["B"][0]} to {rss["B"][1]} | {estimate} |')
lines += ['', '## Limits', '',
          'These are scoped synthetic workloads and the accepted application input named in each plan. They do not prove performance for all paths in a correctness report. Diagnostic exits and wrong baseline results are excluded from ranked comparisons. No new full correctness-suite result is claimed by this measurement task.', '',
          'Local-count labels count generated base mutable locals. Parameters, counters, and result or receiver bindings add visible entries. These inputs do not isolate the exact inline-capacity boundary. Global state, holder kills, and deep named-frame costs remain outside these local-count tests.', '',
          'R1 gain covers scalar equality and inequality inside if statements at four base-local counts. Adapted array and slice equality, equality used as an ordinary value, and global or deep-frame snapshot costs are unmeasured. The result does not prove a gain on those paths.', '',
          'R5 and R9 measure whole O0 JIT processes, including compilation and execution. The other items measure whole compiler check processes. Generated-program runtime is unmeasured for those compiler-only changes. Standalone TinyCC pass cost, JIT native code size, allocation counts, editor latency, and non-x86 execution are unmeasured.', '',
          'R5 inherited its stack limit; that value was not captured. Later plans record a 64 MiB stack limit. Known competing heavy jobs were held. Normal host services remained active. Controls rejected unstable blocks, and hardware throttle counters were not available. A noise park has no ranked ratio or confidence interval and does not establish zero cost.', '',
          'Thermal start checks passed for every retained sample record, including saved setup attempts. Cooling waits happen before process launch. No sample was paused for cooling. The first R5 attempt stopped on competing work and remains excluded. Setup errors and short qualification attempts remain in their record directories.', '']
lease = json.loads((ROOT / 'lease.json').read_text())
if lease['status'] == 'RELEASED':
    lines += ['## Lease closure', '',
              f'The laptop window closed at {lease["released_at"]}. All owned child processes had exited and been reaped. The ledger owner was cleared under its lock. No next lease or landing permission was granted. The audited report checkpoint is `{lease["evidence_checkpoint"]}`.', '',
              'Records: [release command and status](r2-measurements/access/lease-release-command.json), [ledger after release](r2-measurements/access/performance-lock-after.json), and [closure notices to held owners](r2-measurements/access/window-closed.json).', '']
report = REPO / 'docs/goose-r2-measurements.md'
report.write_text(report.read_text() + '\n'.join(lines))
print(report, flush=True)
