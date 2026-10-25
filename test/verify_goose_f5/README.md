# Finding 5 verification

Scope: verify the tail-call accumulator finding from `hunt/astra-goose-r1`.
The reviewed baseline and local master are `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
No product changes, full suite, benchmarks, or timing tests are permitted.

The fixture copies only `leave_arg` from the hunt fixture and calls it with 0, 1, 2, and 3.
Expected results are 0, 100, 110, and 120. The argument's `return 100` exits the current frame.
It abandons that frame's pending addition. Each outer frame adds 10.

The branch scan ran after both remotes were fetched. No unmerged commit changes
`src/optimize_tre.h`. The unmerged change to `src/optimize.h` adds benchmark roots;
it does not change the tail-recursion pass. No covering fix was found.
Raw branch refs and the optimizer diff are in `evidence/branch_scan.txt`.

Run the focused check with a compiler built from master:

```sh
python3 test/verify_goose_f5/check_abandoned_accumulator.py --goose /path/to/goose --evidence-dir test/verify_goose_f5/evidence
```

Executable results and the final verdict will be added after the focused check.
