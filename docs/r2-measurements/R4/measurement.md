# R4 measurement

NEUTRAL: candidate / baseline 0.999976, 95% paired bootstrap CI [0.996313, 1.004572].

Exact builds and source checks: [builds.json](builds.json), [audit.json](audit.json). Frozen inputs, commands and protocol: [plan.json](plan.json). Raw samples, child streams, controls and thermal traces are retained beside this report. The source correction and its prior correctness limits are in [fix-report.md](fix-report.md).

| Workload | Role | Accepted blocks | Ratio | 95% CI |
| --- | --- | ---: | ---: | --- |
| scalar | primary | 30 | 1.003602 | [0.994425, 1.008489] |
| fixed | primary | 30 | 1.003198 | [0.995151, 1.011453] |
| slice | primary | 30 | 0.995679 | [0.990046, 1.011265] |
| untyped | primary | 30 | 0.994832 | [0.987112, 1.004138] |
| generic_explicit_slice | primary | 30 | 1.002606 | [0.995058, 1.012065] |
| compiler_control | control | 30 | 1.000451 | [0.995631, 1.004063] |

Accepted start Tctl: 52.250 to 60.000 C. Accepted control range, including warmups: 0.908610 to 1.099838. Rejected blocks: 7. Early stop: False.

Process peak RSS range: A 127860 to 381068 KiB; B 127956 to 381080 KiB. Compiler file size: A 7161816 bytes; B 7161816 bytes. ELF section sizes are in A-size.stdout and B-size.stdout. RSS is process peak memory, not allocation count or retained heap.

Limits: these synthetic compiler-path or JIT inputs cover the named cells, not all programs or every path in the correctness report. Newly accepted programs that the baseline rejects are excluded from performance comparisons. No allocation-count or native non-x86 result is claimed.

Measurement scope: complete compiler check subprocesses; no generated-program runtime timing.

Landing recommendation: park as unproven.
