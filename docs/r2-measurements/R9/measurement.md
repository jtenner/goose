# R9 measurement

LOSS: candidate / baseline 2.252057, 95% paired bootstrap CI [2.243906, 2.260175].

Exact builds and source checks: [builds.json](builds.json), [audit.json](audit.json). Frozen inputs, commands and protocol: [plan.json](plan.json). Raw samples, child streams, controls and thermal traces are retained beside this report. The source correction and its prior correctness limits are in [fix-report.md](fix-report.md).

| Workload | Role | Accepted blocks | Ratio | 95% CI |
| --- | --- | ---: | ---: | --- |
| pool_equal | primary | 30 | 2.716415 | [2.699542, 2.734650] |
| pool_last_mismatch | primary | 30 | 2.548080 | [2.540641, 2.566562] |
| pool_null | primary | 30 | 2.757223 | [2.737277, 2.778304] |
| self_null | primary | 30 | 1.347835 | [1.332217, 1.354170] |
| scalar_control | control | 30 | 1.002408 | [0.997503, 1.005687] |

Accepted start Tctl: 51.375 to 60.000 C. Accepted control range, including warmups: 0.925410 to 1.089223. Rejected blocks: 9. Early stop: False.

Process peak RSS range: A 12060 to 12620 KiB; B 11928 to 12628 KiB. Compiler file size: A 7161816 bytes; B 7175488 bytes. ELF section sizes are in A-size.stdout and B-size.stdout. RSS is process peak memory, not allocation count or retained heap.

Limits: these synthetic compiler-path or JIT inputs cover the named cells, not all programs or every path in the correctness report. Newly accepted programs that the baseline rejects are excluded from performance comparisons. No allocation-count or native non-x86 result is claimed.

Landing recommendation: park the measured loss.
