# Goose features for Slipstream

Ranked draft. No source code is changed.

## Ranked shortlist

The engine and binary optimizer needs mostly separate. Seven proposals remain useful if Starshine owns binary optimization. The Wasm optimizer port drops out. File output and LEB writing have less value in the engine-only case. FunctionFacts is engine analysis as well as optimizer input; do not classify all `facts_*` code as binary-optimizer code.

1. **`std::checked_add`, `std::checked_mul`, and `std::checked_align_up` — small; engine.** Replace repeated fallible extent arithmetic. The source has 36 explicit maximum-value guard expressions across 19 files.
2. **Compiler builtin `size_of<T>()` for fixed-size Goose types — small; engine.** Replace duplicated record widths in budget and ABI planning: 15 fact-pool cases and 13 validation-table widths.
3. **Bounded file-handle operations in `os` — medium; both.** Add `File`, `open_read`, `open_write`, `file_size`, `read_at`, `write_at`, and `close`. Preserve streaming input and positional output. There are 27 input-adapter calls in eight files and five optimizer-output calls in one file.
4. **Block-scoped `defer` — medium; engine, with optimizer use.** Restore callback state and release normally scoped resources. Six callback wrappers illustrate the need; fatal and contained-abort cleanup need separate rules.
5. **Extend `binary` with streaming, width-checked LEB and complete fixed-width codecs — medium; both.** Consolidate codecs used by validation, native compilation, and Redline. Existing unsigned slice parsing is not a full replacement.
6. **Compiler/runtime `thread_poll` and `thread_wait_any` — medium; engine.** Replace the collector's one-supervisor-per-helper workaround. This is one implementation site, multiplied by up to seven helper supervisors per Store.
7. **Opt-in data-stack capacity, preparation, and trim accounting — large; engine.** Move stack ownership facts into Goose instead of duplicating them in native adapters. The fact pipeline has 46 `fact_prepare` calls in ten files.
8. **Goose-owned Wasm target through generated C and checked data stacks — large; binary optimizer.** Enable the parked optimizer-under-Node plan. Checked native growth alone is estimated at 10–20 engineering days; the complete first port is much larger.

## Engine-only shortlist

1. Checked extent arithmetic — small.
2. Fixed-type `size_of<T>()` — small.
3. Bounded positional file input — medium; omit the optimizer output layer.
4. Block-scoped `defer` — medium.
5. Streaming LEB and fixed-width reads — medium; omit optimizer encoding and size helpers.
6. Thread completion polling and wait-any — medium.
7. Data-stack capacity and page accounting — large.

The order is unchanged. The Wasm target is not required for Slipstream to execute Wasm: its current compiler emits native machine code. A future requirement to run the engine itself inside Wasm would be a different project.

## Scope and source identities

- Goose baseline: `54cb8342bcaaacb4382e78cfeea47a8faa526b1b`.
- Slipstream baseline: `748ebe9b45bda5bbb658b371d5c38f41e2164e83`.
- Survey branch: `survey/goose-for-slipstream`.
- Slipstream is read-only evidence. Local changes to `experiment.md` and the untracked `experiment-results.md` are outside the survey.
- No `AGENTS.md` was found in the Goose worktree, main checkout, or parent paths. The supplied project rules apply. Slipstream's `AGENTS.md` requires low memory use, streaming validation, a reusable 64 KiB input buffer, compact indexes, and no file-access C library calls.

## Method

Count source occurrences at the pinned Slipstream revision. Separate helper definitions, use sites, files, and independent implementations. A repeated call is evidence of reach, not proof of repeated implementation work. Check each candidate against Goose documentation, standard library, compiler, and runtime. Separate existing features from missing features. Rank benefit per implementation cost, with risks and measurement gates. Do not infer speed gains from source counts.

The parked Wasm reports are on `feat/optimizer-wasm-build` (`docs/optimizer-wasm.md`) and `investigate/wasm-target-optimizer` (`docs/optimizer-goose-wasm.md`). Read their committed contents without switching the Slipstream checkout.
