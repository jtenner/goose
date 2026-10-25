Verification scope: Goose hunt finding 4 only

Branch: `verify/goose-f4-tre-arg`.
Reviewed baseline and local master: `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
Hunt report: `hunt/astra-goose-r1` at `f536e0b5`.

The fixture copies only `keep_first` from the hunt fixture and adds two calls.
The first call, `(7, 0)`, is a base-case control. The second, `(7, 3)`, must
retain 7 as the first argument before the second argument changes the current
frame's x. Both expected outputs are 7.

This checker exits 1 if either optimization level changes the result.
No product code changes, full suite, benchmarks, or timing checks are in scope.
Branch-fix audit and execution evidence will follow in a second checkpoint.
