### R7: A break whose value already returned creates a false exit

Severity: medium. Source: `src/typecheck_flow.h:2152`; consumers at lines 1744 and 1829.

`fn get() -> i64 { loop { break { return 7; 3 }; }; }` must return `7`. Actual: rejection with `function get can fall off the end without returning value(s)`. A block instead of the loop has the same error. Placing `unknown()` after that loop reports an unknown function, although section 7.3 says unreachable suffixes are not checked.

Checking the break value makes control unreachable. `NoteBreak` still sets `hasbreak` before its reachability check. The enclosing construct then restores reachability from that flag. The unreachable break value also enters type joins. Fix brief: record neither an exit nor a joined break value when value evaluation has already left control flow. Cover both loop and block consumers and suffix pruning.

Reproduce with the R6 command. Loop, block, and unreachable-suffix fixtures fail for the stated reasons. The direct `loop { return 7; };` control passes and prints `7`.

