# Goose R2 measurements

Ratio is candidate / baseline. Less than 1 is faster. Only complete stable pairs have a ranked estimate. NEUTRAL with no ratio or CI is a measured control-noise park, not an estimate of zero effect. An empty verdict means unmeasured. Neutral or noisy results park as unproven. Losses park. A gain is only ready for owner review; this task lands and pushes nothing.

Source handoff: `9f5c5c89cf24793ae76ba5e082432a3da304fe84:docs/goose-r2-fix-wave.md`. All exact heads and baseline ancestry were checked. Baseline A is `3ef85aa33971632971c80665f4b3dca7d4131dbc`; B is `67ad0726167292029f3dce9c28e370db48e625cc`. Builds are separate archives of each exact commit, Clang 19.1.7, Release `-O2 -DNDEBUG`, no builtin packages, fixed version text `r2-measurement`. Build commands, cache, binary and archive hashes, sizes, and final source audits are in each record.

The user grants this work the single laptop lease. Local execution is in the Podman container on the Ryzen 7 8845HS laptop. k10temp Tctl is checked by device name and label before each sample. The start limit is 60 C, with up to 600 seconds of cooling. Processes run without suspension. CPU 2 is pinned; host settings are recorded in [environment.json](r2-measurements/environment.json). Allocation counts and hardware throttle counters are not available in this harness. Peak RSS is read by a small C parent with wait4, so a large Python parent does not impose its RSS floor.

Protocol: fresh processes; alternating ABBA/BAAB blocks; two accepted warmups and ten accepted measured blocks per round, at most three replacements; three rounds unless the user early-loss rule applies after round one. Each block has A second/first and B second/first controls; either ratio outside [0.90,1.10] rejects the block. A block ratio is sqrt(B1*B2/(A1*A2)). Cell points are exp(median(log(block ratio))). The primary aggregate is the equal-weight geometric mean of primary cell points. Paired bootstrap uses 20,000 within-cell block resamples and independent cell resamples for the aggregate, seed 20261029, percentile 95% intervals. Calibration is excluded. Each frozen plan gives exact commands and thresholds.

Lease and quiet-window evidence: [lease](r2-measurements/lease.json), [owner acknowledgements](r2-measurements/access/quiet-acks.json), [prior global ledger](r2-measurements/access/performance-lock-before.json), [retained block protocol](r2-measurements/access/retained-paired-protocol.md). SSH rejects the available key and Desktop Commander is offline; local sensor and project access are sufficient. R5 attempt 1 stopped at a start gate when new Doom builds appeared. That partial attempt has no complete round and is excluded from its restart. The Doom owner then held its task and both workers.

| ID | Branch | Full head | Baseline | State | Verdict | Paired ratio [95% CI] | Record | Limits | Landing recommendation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R5 | `fix/goose-r2-r5` | `3e7a2ba5c14559e2dc2cc0ca9d6f4ace2bc5400f` | A | MEASURED | NEUTRAL | 0.999828 [0.997826, 1.002923] | [record](r2-measurements/R5/measurement.md) | O0 JIT common ABI paths; mixed external ABI cost unmeasured. | Park as unproven. |
| R9 | `fix/goose-r2-r9` | `d2347a9070f2c9097bd7ca8b812e16778c140a48` | A | MEASURED | LOSS | 2.252057 [2.243906, 2.260175] | [record](r2-measurements/R9/measurement.md) | O0 JIT, u32 fixed pool links and null self links; other layouts unmeasured. | Park the loss. |
| R11 | `fix/goose-r2-r11` | `b3565fb3b9594683df90ac0147a09e29fbdfe6d0` | A | MEASURED_NOISE | NEUTRAL | unavailable: control gate | [record](r2-measurements/R11/measurement.md) | Control replacement limit exhausted; partial pairs are not ranked. | Park as unproven. |
| R12 | `fix/goose-r2-r12` | `0be7c226df0b418b91a512103ddafead8e9fb558` | A | MEASURED_NOISE | NEUTRAL | unavailable: control gate | [record](r2-measurements/R12/measurement.md) | Control replacement limit exhausted; partial pairs are not ranked. | Park as unproven. |
| R7 | `fix/goose-r2-r7` | `4e1b9e5ea438d81a50893e567f0bf0259fb522fe` | A | MEASURED_NOISE | NEUTRAL | unavailable: control gate | [record](r2-measurements/R7/measurement.md) | Control replacement limit exhausted; partial pairs are not ranked. | Park as unproven. |
| R6 | `fix/goose-r2-r6` | `fc7ce065a9e1baca023bea6810b246f5e4b96b7d` | A | MEASURED_NOISE | NEUTRAL | unavailable: control gate | [record](r2-measurements/R6/measurement.md) | Control replacement limit exhausted; partial pairs are not ranked. | Park as unproven. |
| R3 | `fix/goose-r2-r3` | `4158ce65cb63efe8f57febfe6ecfa4ce022aa17b` | A | MEASURED_NOISE | NEUTRAL | unavailable: control gate | [record](r2-measurements/R3/measurement.md) | Control replacement limit exhausted; partial pairs are not ranked. | Park as unproven. |
| R4 | `fix/goose-r2-r4` | `636fd5445715827b6795b4414b1b8ab28487b72b` | A | MEASURED | NEUTRAL | 0.999976 [0.996313, 1.004572] | [record](r2-measurements/R4/measurement.md) | Accepted block joins; baseline-rejected generic forms excluded. | Park as unproven. |
| R1 | `fix/goose-r2-r1` | `dd8c82c55e65706e5f3d54f0befc57a4dbd8a129` | B | MEASURED | GAIN | 0.921954 [0.917738, 0.928032] | [record](r2-measurements/R1/measurement.md) | 1/16/64/256 locals; global/kill/editor paths unmeasured. | Ready for owner review; no landing here. |
| R2 | `fix/goose-r2-r2` | `e63e314fd468962a054050c67462a61fc92628bd` | B | MEASURED_NOISE | NEUTRAL | unavailable: control gate | [record](r2-measurements/R2/measurement.md) | Control replacement limit exhausted; partial pairs are not ranked. | Park as unproven. |
| R10 | `fix/goose-r2-r10` | `db99287e9f09314e1c08a1c8fae39e0d747a6eed` | B | MEASURED_NOISE | NEUTRAL | unavailable: control gate | [record](r2-measurements/R10/measurement.md) | Control replacement limit exhausted; partial pairs are not ranked. | Park as unproven. |
| R8 | `fix/goose-r2-r8` | `276bfa4b6ea0e83b9bd9c916a25a8815f98f0673` | B | MEASURED | NEUTRAL | 0.998862 [0.994996, 1.002792] | [record](r2-measurements/R8/measurement.md) | Accepted numeric joins; baseline-rejected forms excluded. | Park as unproven. |

Audited dispositions: 12/12 (ranked results or noise parks). No items remain unattempted. Per-item reports state workload coverage, missing paths, runtime and memory results, binary size, control drift, rejections, thermal range, and cleanup evidence.

## Final audit and checkpoints

All twelve items have a retained disposition. The final audit recalculates controls and paired ratios from raw subprocess times, checks every active child status and stream hash, checks thermal starts, verifies frozen input and harness hashes, repeats the ranked bootstrap calculation, and checks each indexed evidence blob in its checkpoint commit. Source and binary audits ran before scratch cleanup. All twelve scratch directories are absent. No fix was landed or pushed.

The checkpoint below preserves the evidence before cleanup. The next checkpoint, or the final report commit, also preserves its cleanup record. Full audit results are in [final-audit.json](r2-measurements/final-audit.json).

| ID | Evidence checkpoint | Recorded samples | Rejected blocks | Highest recorded start Tctl |
| --- | --- | ---: | ---: | ---: |
| R5 | `27ffe7c52dc3eefcad074faca8e3c70a6dc29f6e` | 652 | 3 | 60.000 C |
| R9 | `d62b282f75ba9715c539cb9ba9ea96c1539e5b07` | 696 | 9 | 60.000 C |
| R11 | `74f9cedaa93ac6c547f68e0901c9dc4124d643e5` | 130 | 6 | 60.000 C |
| R12 | `c3f33b0943f872d753b18f40919d3ba2b5084ffa` | 254 | 14 | 60.000 C |
| R7 | `953d12dc13117a4844cc48a236f73563aabac9c4` | 258 | 9 | 60.000 C |
| R6 | `1d52938a2845b824cb65be9961240ad6b1ff00e0` | 196 | 6 | 60.000 C |
| R3 | `39815991f443e758ec39b0fc13633960e39eaacf` | 200 | 11 | 60.000 C |
| R4 | `3091e0afa78f6dc647da38ded537fc0721a58b12` | 808 | 7 | 60.000 C |
| R1 | `ac0ce91e6cfb93ed73a060305d8c592e41d2d22f` | 710 | 15 | 60.000 C |
| R2 | `b872140aedbafb3c1afbba0ac2a7d08d09b52f00` | 568 | 8 | 60.000 C |
| R10 | `114950e9563412022760f48c44e0474a3051d4c3` | 690 | 7 | 60.000 C |
| R8 | `c9d1a64843044ea3ad3499200583e809035afb72` | 556 | 9 | 60.000 C |

## Memory and compiler size

A is baseline; B is candidate. Compiler file size is from the frozen build. ELF text, data, and BSS sizes are in each record. Peak RSS is process peak memory, including parsing and compilation. It is not an allocation count or retained heap measure. The paired memory estimate uses the same accepted timing blocks, primary-cell weights, and 20,000 paired bootstrap resamples as the runtime estimate. It does not change the runtime verdict. Noise parks have no ranked memory ratio. Raw ranges include qualification and warmups. Details and cell medians are in [memory-summary.json](r2-measurements/memory-summary.json).

| ID | Compiler bytes A / B | Peak RSS KiB A range / B range | Paired RSS B/A [95% CI] |
| --- | ---: | --- | --- |
| R5 | 7161816 / 7161904 | 15124 to 18780 / 15216 to 18772 | 1.000587 [0.999306, 1.002219] |
| R9 | 7161816 / 7175488 | 12060 to 12620 / 11928 to 12628 | 1.001841 [1.000567, 1.003214] |
| R11 | 7161816 / 7161816 | 13772 to 193812 / 13800 to 193736 | unavailable: control gate |
| R12 | 7161816 / 7161816 | 32976 to 54536 / 33336 to 54488 | unavailable: control gate |
| R7 | 7161816 / 7161816 | 34640 to 380944 / 34612 to 380956 | unavailable: control gate |
| R6 | 7161816 / 7161816 | 39560 to 380984 / 39944 to 381020 | unavailable: control gate |
| R3 | 7161816 / 7161816 | 44404 to 381012 / 44340 to 380968 | unavailable: control gate |
| R4 | 7161816 / 7161816 | 127860 to 381068 / 127956 to 381112 | 0.999853 [0.999648, 1.000081] |
| R1 | 7214784 / 7215056 | 24572 to 56868 / 24584 to 56952 | 1.000733 [0.999755, 1.001425] |
| R2 | 7214784 / 7214784 | 60628 to 381112 / 60668 to 381028 | unavailable: control gate |
| R10 | 7214784 / 7214864 | 29900 to 381056 / 29832 to 381248 | unavailable: control gate |
| R8 | 7214784 / 7215200 | 154968 to 381056 / 155024 to 381072 | 1.000107 [0.999796, 1.000359] |

## Limits

These are scoped synthetic workloads and the accepted application input named in each plan. They do not prove performance for all paths in a correctness report. Diagnostic exits and wrong baseline results are excluded from ranked comparisons. No new full correctness-suite result is claimed by this measurement task.

Local-count labels count generated base mutable locals. Parameters, counters, and result or receiver bindings add visible entries. These inputs do not isolate the exact inline-capacity boundary. Global state, holder kills, and deep named-frame costs remain outside these local-count tests.

R1 gain covers scalar equality and inequality inside if statements at four base-local counts. Adapted array and slice equality, equality used as an ordinary value, and global or deep-frame snapshot costs are unmeasured. The result does not prove a gain on those paths.

R5 and R9 measure whole O0 JIT processes, including compilation and execution. The other items measure whole compiler check processes. Generated-program runtime is unmeasured for those compiler-only changes. Standalone TinyCC pass cost, JIT native code size, allocation counts, editor latency, and non-x86 execution are unmeasured.

R5 inherited its stack limit; that value was not captured. Later plans record a 64 MiB stack limit. Known competing heavy jobs were held. Normal host services remained active. Controls rejected unstable blocks, and hardware throttle counters were not available. A noise park has no ranked ratio or confidence interval and does not establish zero cost.

Thermal start checks passed for every retained sample record, including saved setup attempts. Cooling waits happen before process launch. No sample was paused for cooling. The first R5 attempt stopped on competing work and remains excluded. Setup errors and short qualification attempts remain in their record directories.

## Lease closure

The laptop window closed at 2026-10-29T05:12:54.466013+00:00. All owned child processes had exited and been reaped. The ledger owner was cleared under its lock. No next lease or landing permission was granted. The audited report checkpoint is `fa067a1cfa6a55cd1fb9db14e19cf00317d3c3ae`.

Records: [release command and status](r2-measurements/access/lease-release-command.json), [ledger after release](r2-measurements/access/performance-lock-after.json), and [closure notices to held owners](r2-measurements/access/window-closed.json).
