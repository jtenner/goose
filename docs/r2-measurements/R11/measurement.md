# R11 control-noise park

NEUTRAL is an unproven noise park. No ranked fix ratio or confidence interval is available. The fixed control gate exhausted its replacement allowance. No loss or gain is inferred from partial blocks. No additional rounds or tuning runs were used to seek a different result.

Both exact builds passed. Qualification checks returned the expected output. Source and binary hashes passed the final audit. This stop is from the predefined control gate, not the round-one early-loss rule.

| Cell | Measured attempts | Accepted | Rejected | Ranked |
| --- | ---: | ---: | ---: | --- |
| plain_alias | 13 | 9 | 4 | no |
| const_alias | 0 | 0 | 0 | no |
| generic_const_plain | 0 | 0 | 0 | no |
| explicit_const_generic | 0 | 0 | 0 | no |
| compiler_control | 0 | 0 | 0 | no |

Recorded sample starts, including qualification and warmups: 51.750 to 60.000 C. All child checks returned status 0 and expected stdout. Each raw pair, control, rejection, process peak RSS, CPU time, and thermal trace is retained.

A: compiler 7161816 bytes; observed process peak RSS 13772 to 193812 KiB. These are diagnostic observed ranges, not a ranked memory comparison.
B: compiler 7161816 bytes; observed process peak RSS 13800 to 193736 KiB. These are diagnostic observed ranges, not a ranked memory comparison.

Limits: only the listed partial blocks and warmups completed. Remaining cells and rounds have no ranked result. Allocation counts, editor analysis, and generated-program runtime are unmeasured. Commands, input hashes, frozen harness, and protocol are in [plan.json](plan.json); exact heads and binary hashes are in [builds.json](builds.json); source checks and exact partial ratios and controls are in [audit.json](audit.json).

Landing recommendation: park as unproven.
