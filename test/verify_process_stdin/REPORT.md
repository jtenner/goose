# Process stdin verification

Scope: finding 10 in `hunt/astra-goose-r1:BUG_HUNT_REPORT.md`.
Hunt source: `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
Hunt report branch tip: `f536e0b5ba832e03d8f90d82d6db1738a68bfa5f`.

Verification only. No product changes, child execution, hang tests, full suite,
benchmarks, or timing tests. The old prebuilt Goose binary is not used.

Checkpoint 1 records the branch audit and the focused checker before execution.
`evidence/branch_audit.txt` records fetched local and remote branch tips and the
three process source blobs. Branches with different source require review.

The checker builds the real `src/process.cpp` and vendored subprocess library.
Linux ELF link wrappers replace process creation, pipe reads, and process waits.
Real pipes and `fcntl` checks record whether the stdin writer is open at the
first stdout read and closed before the later join wait. A synthetic EOF allows
join to run; it is not a result from a child. A failing check exits 1 when an open
stdin writer and a blocking output descriptor are both found at the first read.
The join close is the control. No child is created by this check.

Run: `python3 test/verify_process_stdin/run_check.py`.
