# Goose features for Slipstream

Survey in progress. No source code is changed.

## Scope and source identities

- Goose baseline: `54cb8342bcaaacb4382e78cfeea47a8faa526b1b`.
- Slipstream baseline: `748ebe9b45bda5bbb658b371d5c38f41e2164e83`.
- Survey branch: `survey/goose-for-slipstream`.
- Slipstream is read-only evidence. Local changes to `experiment.md` and the untracked `experiment-results.md` are outside the survey.
- No `AGENTS.md` was found in the Goose worktree, main checkout, or parent paths. The supplied project rules apply. Slipstream's `AGENTS.md` requires low memory use, streaming validation, a reusable 64 KiB input buffer, compact indexes, and no file-access C library calls.

## Method

Count source occurrences at the pinned Slipstream revision. Separate helper definitions, use sites, files, and independent implementations. A repeated call is evidence of reach, not proof of repeated implementation work. Check each candidate against Goose documentation, standard library, compiler, and runtime. Separate existing features from missing features. Rank benefit per implementation cost, with risks and measurement gates. Do not infer speed gains from source counts.

The parked Wasm reports are on `feat/optimizer-wasm-build` (`docs/optimizer-wasm.md`) and `investigate/wasm-target-optimizer` (`docs/optimizer-goose-wasm.md`). Read their committed contents without switching the Slipstream checkout.
