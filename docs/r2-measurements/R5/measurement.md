# R5 measurement

NEUTRAL: candidate / baseline 0.999828, 95% paired bootstrap CI [0.997826, 1.002923].

Exact builds and source checks: [builds.json](builds.json), [audit.json](audit.json). Frozen inputs, commands and protocol: [plan.json](plan.json). Raw samples, child streams, controls and thermal traces are retained beside this report. The source correction and its prior correctness limits are in [fix-report.md](fix-report.md).

| Workload | Accepted blocks | Ratio | 95% CI |
| --- | ---: | ---: | --- |
| scalar | 30 | 0.995599 | [0.988168, 1.004064] |
| integers | 30 | 1.003969 | [1.001969, 1.009757] |
| floats | 30 | 0.999833 | [0.995242, 1.006854] |
| nested | 30 | 0.999807 | [0.997709, 1.003309] |
| array | 30 | 0.999949 | [0.997935, 1.005336] |

Accepted start Tctl: 51.375 to 60.000 C. Accepted control range, including warmups: 0.918545 to 1.097489. Rejected blocks: 3. Early stop: False.

Process peak RSS range: A 15124 to 18780 KiB; B 15216 to 18772 KiB. Compiler file size: A 7161816 bytes; B 7161904 bytes. ELF section sizes are in A-size.stdout and B-size.stdout. RSS is process peak memory, not allocation count or retained heap.

Coverage: end-to-end O0 JIT compilation and successful execution for scalar, integer, float, nested integer, and fixed-array aggregate calls and returns. All runs print the checked checksum `true`. Mixed external ABI cases whose baseline output is wrong are excluded from timing; their performance is unmeasured. Register exhaustion, mixed callbacks, bitfields and unions retain the source report correctness evidence but have no new timing result. JIT native code size and allocation counts are not exposed by this harness. This common-path result does not prove a gain for the corrected ABI cases.

The first attempt was stopped before a sample when uncoordinated Doom builds appeared. Its partial blocks and setup failures are in attempt-1-contention and are not pooled. Prior short qualification trials and the reserved-name generator error are retained; no diagnostic exit is compared with successful work.

Landing recommendation: park as unproven.
