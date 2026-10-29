# R12 control-noise park

NEUTRAL is an unproven noise park. No ranked fix ratio or confidence interval is available. The fixed control gate exhausted its replacement allowance. No loss or gain is inferred from partial blocks. No additional rounds or tuning runs were used to seek a different result.

Both exact builds passed. Qualification checks returned the expected output. Source and binary hashes passed the final audit. This stop is from the predefined control gate, not the round-one early-loss rule.

| Cell | Measured attempts | Accepted | Rejected | Ranked |
| --- | ---: | ---: | ---: | --- |
| short_forward | 12 | 10 | 2 | no |
| long_forward | 11 | 10 | 1 | no |
| long_reverse | 10 | 10 | 0 | no |
| conditional_activation | 13 | 7 | 6 | no |
| compiler_control | 0 | 0 | 0 | no |

Recorded sample starts, including qualification and warmups: 37.625 to 60.000 C. All child checks returned status 0 and expected stdout. Each raw pair, control, rejection, process peak RSS, CPU time, and thermal trace is retained.

A: compiler 7161816 bytes; observed process peak RSS 32976 to 54536 KiB. These are diagnostic observed ranges, not a ranked memory comparison.
B: compiler 7161816 bytes; observed process peak RSS 33336 to 54488 KiB. These are diagnostic observed ranges, not a ranked memory comparison.

Limits: only the listed partial blocks and warmups completed. Remaining cells and rounds have no ranked result. Allocation counts, editor analysis, and generated-program runtime are unmeasured. Commands, input hashes, frozen harness, and protocol are in [plan.json](plan.json); exact heads and binary hashes are in [builds.json](builds.json); source checks and exact partial ratios and controls are in [audit.json](audit.json).

Landing recommendation: park as unproven.
