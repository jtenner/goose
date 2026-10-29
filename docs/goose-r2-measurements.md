# Goose R2 measurements

Ratio is candidate / baseline. Less than 1 is faster. Only completed, audited pairs have a performance verdict. An empty verdict means unmeasured. Neutral or noisy results park as unproven. Losses park. A gain is only ready for owner review; this task lands and pushes nothing.

Source handoff: `9f5c5c89cf24793ae76ba5e082432a3da304fe84:docs/goose-r2-fix-wave.md`. All exact heads and baseline ancestry were checked. Baseline A is `3ef85aa33971632971c80665f4b3dca7d4131dbc`; B is `67ad0726167292029f3dce9c28e370db48e625cc`. Builds are separate archives of each exact commit, Clang 19.1.7, Release `-O2 -DNDEBUG`, no builtin packages, fixed version text `r2-measurement`. Build commands, cache, binary and archive hashes, sizes, and final source audits are in each record.

The user grants this work the single laptop lease. Local execution is in the Podman container on the Ryzen 7 8845HS laptop. k10temp Tctl is checked by device name and label before each sample. The start limit is 60 C, with up to 600 seconds of cooling. Processes run without suspension. CPU 2 is pinned; host settings are recorded in [environment.json](r2-measurements/environment.json). Allocation counts and hardware throttle counters are not available in this harness. Peak RSS is read by a small C parent with wait4, so a large Python parent does not impose its RSS floor.

Protocol: fresh processes; alternating ABBA/BAAB blocks; two accepted warmups and ten accepted measured blocks per round, at most three replacements; three rounds unless the user early-loss rule applies after round one. Each block has A second/first and B second/first controls; either ratio outside [0.90,1.10] rejects the block. A block ratio is sqrt(B1*B2/(A1*A2)). Cell points are exp(median(log(block ratio))). The primary aggregate is the equal-weight geometric mean of primary cell points. Paired bootstrap uses 20,000 within-cell block resamples and independent cell resamples for the aggregate, seed 20261029, percentile 95% intervals. Calibration is excluded. Each frozen plan gives exact commands and thresholds.

Lease and quiet-window evidence: [lease](r2-measurements/lease.json), [owner acknowledgements](r2-measurements/access/quiet-acks.json), [prior global ledger](r2-measurements/access/performance-lock-before.json), [retained block protocol](r2-measurements/access/retained-paired-protocol.md). SSH rejects the available key and Desktop Commander is offline; local sensor and project access are sufficient. R5 attempt 1 stopped at a start gate when new Doom builds appeared. That partial attempt has no complete round and is excluded from its restart. The Doom owner then held its task and both workers.

| ID | Branch | Full head | Baseline | State | Verdict | Paired ratio [95% CI] | Record | Landing recommendation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R5 | `fix/goose-r2-r5` | `3e7a2ba5c14559e2dc2cc0ca9d6f4ace2bc5400f` | A | MEASURED | NEUTRAL | 0.999828 [0.997826, 1.002923] | [record](r2-measurements/R5/measurement.md) | Park as unproven. |
| R9 | `fix/goose-r2-r9` | `d2347a9070f2c9097bd7ca8b812e16778c140a48` | A | MEASURED | LOSS | 2.252057 [2.243906, 2.260175] | [record](r2-measurements/R9/measurement.md) | Park the loss. |
| R11 | `fix/goose-r2-r11` | `b3565fb3b9594683df90ac0147a09e29fbdfe6d0` | A | UNMEASURED |  | unavailable | [source report](r2-measurements/R11/fix-report.md) | Wait for measurement. |
| R12 | `fix/goose-r2-r12` | `0be7c226df0b418b91a512103ddafead8e9fb558` | A | UNMEASURED |  | unavailable | [source report](r2-measurements/R12/fix-report.md) | Wait for measurement. |
| R7 | `fix/goose-r2-r7` | `4e1b9e5ea438d81a50893e567f0bf0259fb522fe` | A | UNMEASURED |  | unavailable | [source report](r2-measurements/R7/fix-report.md) | Wait for measurement. |
| R6 | `fix/goose-r2-r6` | `fc7ce065a9e1baca023bea6810b246f5e4b96b7d` | A | UNMEASURED |  | unavailable | [source report](r2-measurements/R6/fix-report.md) | Wait for measurement. |
| R3 | `fix/goose-r2-r3` | `4158ce65cb63efe8f57febfe6ecfa4ce022aa17b` | A | UNMEASURED |  | unavailable | [source report](r2-measurements/R3/fix-report.md) | Wait for measurement. |
| R4 | `fix/goose-r2-r4` | `636fd5445715827b6795b4414b1b8ab28487b72b` | A | UNMEASURED |  | unavailable | [source report](r2-measurements/R4/fix-report.md) | Wait for measurement. |
| R1 | `fix/goose-r2-r1` | `dd8c82c55e65706e5f3d54f0befc57a4dbd8a129` | B | UNMEASURED |  | unavailable | [source report](r2-measurements/R1/fix-report.md) | Wait for measurement. |
| R2 | `fix/goose-r2-r2` | `e63e314fd468962a054050c67462a61fc92628bd` | B | UNMEASURED |  | unavailable | [source report](r2-measurements/R2/fix-report.md) | Wait for measurement. |
| R10 | `fix/goose-r2-r10` | `db99287e9f09314e1c08a1c8fae39e0d747a6eed` | B | UNMEASURED |  | unavailable | [source report](r2-measurements/R10/fix-report.md) | Wait for measurement. |
| R8 | `fix/goose-r2-r8` | `276bfa4b6ea0e83b9bd9c916a25a8815f98f0673` | B | UNMEASURED |  | unavailable | [source report](r2-measurements/R8/fix-report.md) | Wait for measurement. |

Completed and audited: 2/12. Remaining items have no performance verdict. Per-item reports state workload coverage, missing paths, runtime and memory results, binary size, control drift, rejections, thermal range, and cleanup evidence.
