# R8 measurement

NEUTRAL: candidate / baseline 0.998862, 95% paired bootstrap CI [0.994996, 1.002792].

Exact builds and source checks: [builds.json](builds.json), [audit.json](audit.json). Frozen inputs, commands and protocol: [plan.json](plan.json). Raw samples, child streams, controls and thermal traces are retained beside this report. The source correction and its prior correctness limits are in [fix-report.md](fix-report.md).

| Workload | Role | Accepted blocks | Ratio | 95% CI |
| --- | --- | ---: | ---: | --- |
| signed_joins | primary | 30 | 0.999833 | [0.995365, 1.003276] |
| u64_joins | primary | 30 | 0.996762 | [0.990414, 1.006156] |
| nested_match_break | primary | 30 | 0.999996 | [0.992712, 1.004371] |
| compiler_control | control | 30 | 1.004740 | [0.996368, 1.015145] |

Accepted start Tctl: 52.125 to 60.000 C. Accepted control range, including warmups: 0.915388 to 1.072647. Rejected blocks: 9. Early stop: False.

Process peak RSS range: A 154968 to 381056 KiB; B 155024 to 381072 KiB. Compiler file size: A 7214784 bytes; B 7215200 bytes. ELF section sizes are in A-size.stdout and B-size.stdout. RSS is process peak memory, not allocation count or retained heap.

Limits: these synthetic compiler-path or JIT inputs cover the named cells, not all programs or every path in the correctness report. Newly accepted programs that the baseline rejects are excluded from performance comparisons. No allocation-count or native non-x86 result is claimed.

Measurement scope: complete compiler check subprocesses; no generated-program runtime timing.

Landing recommendation: park as unproven.
