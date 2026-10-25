Verify hunt finding 6 only: casts must read the rounded source f32 value.

Baseline and local master: `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
Hunt branch: `hunt/astra-goose-r1` at `f536e0b5ba832e03d8f90d82d6db1738a68bfa5f`.
Verification branch: `verify/goose-f6-f32-cast`.

Check local and remote unlanded branches first. Compare the source trace and
run only the focused f32 cast test against a fresh compiler from master.
The controls check a stored, written f32 and an f64 constant.
Do not change product code. Do not run full suites, benchmarks, or timing.
Save raw outputs and build identity. Checker exit 1 means a value mismatch;
exit 2 means execution or output-shape failure.
