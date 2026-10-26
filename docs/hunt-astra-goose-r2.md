# Goose correctness hunt, round 2

Status: in progress. A finding is counted only after a focused reproduction confirms it.

Source baseline: `d4dd45a53c4311b97c3a5d55af60ff73ad98fedf` on `hunt/astra-goose-r2`.

## Scope and rules

The round 1 report was read from `hunt/astra-goose-r1:BUG_HUNT_REPORT.md` before review. All eleven findings and their fix areas are excluded: min/max reassociation, tail recursion rewriting, f32 constant cast rounding, LSP completion and call hierarchy, UTF-8 iteration, line input, fixed decimal formatting, and process wrappers. All benchmark tooling and native benchmark code are excluded.

This round checks ordinary compiler semantics in type checking, C generation, and the bundled TinyCC backend. Only small functional tests are allowed. No benchmarks, timing, measurement leases, or full test suites. No product code changes.

No project `AGENTS.md` exists in this worktree, its parent directories, or the main checkout. The rules supplied in the conversation apply. No Claude review is used. The T3 Codex provider probe failed with exit code 1; six native GPT-6.1-Sol workers with high reasoning cover separate areas.

## Review assignments

- Calls and types: overloads, generics, return types.
- Expressions and builtins: operators, coercion, type inference.
- Aggregate C generation: construction, enums, optional values.
- Control-flow C generation: statements, calls, evaluation order.
- TinyCC: generated C, numeric and ABI behavior.
- Type-checking flow: return types, match, loops, expansion.
- Parent: build provenance, independent reproduction, report checkpoints.

## Validation

A local compiler build from the source baseline is in progress. The pre-existing main-checkout executable supports early investigation only; its build identity is unknown. Final findings must use the local build.

## Verified findings

None yet.

## Coverage and limits

Review is in progress. A checked path is not a claim that its whole subsystem is free of bugs.
