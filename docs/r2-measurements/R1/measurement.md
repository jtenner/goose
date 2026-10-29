# R1 measurement

GAIN: candidate / baseline 0.921954, 95% paired bootstrap CI [0.917738, 0.928032].

Exact builds and source checks: [builds.json](builds.json), [audit.json](audit.json). Frozen inputs, commands and protocol: [plan.json](plan.json). Raw samples, child streams, controls and thermal traces are retained beside this report. The source correction and its prior correctness limits are in [fix-report.md](fix-report.md).

| Workload | Role | Accepted blocks | Ratio | 95% CI |
| --- | --- | ---: | ---: | --- |
| equality_locals_1 | primary | 30 | 0.898613 | [0.892712, 0.907806] |
| equality_locals_16 | primary | 30 | 0.900869 | [0.894383, 0.910628] |
| equality_locals_64 | primary | 30 | 0.920926 | [0.917086, 0.930697] |
| equality_locals_256 | primary | 30 | 0.969123 | [0.954063, 0.982882] |
| compiler_control | control | 30 | 0.983930 | [0.976220, 0.998923] |

Accepted start Tctl: 51.875 to 60.000 C. Accepted control range, including warmups: 0.901356 to 1.099973. Rejected blocks: 15. Early stop: False.

Process peak RSS range: A 24584 to 56868 KiB; B 24584 to 56952 KiB. Compiler file size: A 7214784 bytes; B 7215056 bytes. ELF section sizes are in A-size.stdout and B-size.stdout. RSS is process peak memory, not allocation count or retained heap.

Limits: these synthetic compiler-path or JIT inputs cover the named cells, not all programs or every path in the correctness report. Newly accepted programs that the baseline rejects are excluded from performance comparisons. No allocation-count or native non-x86 result is claimed.

Measurement scope: complete compiler check subprocesses; no generated-program runtime timing.

Landing recommendation: ready for owner review; no landing in this task.
