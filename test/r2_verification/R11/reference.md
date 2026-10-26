# R11 source material

Fixture commit: `5739c77356f6cabba47bac3ded6086bf698494d1`.

## R11: Switching a const enum to variable mode removes const

Severity: medium. Source: `src/resolve.h:208–214` and `src/typecheck.h:1050`.

With `type Frozen = const E`, a variable declared `Frozen..` accepts a write to its integer payload. The same write through `const E..` is rejected. A generic `T..` with `T = const E` has the same failure; writing `const T..` restores rejection. Type aliases and generic substitution must preserve the const qualifier.

The resolver's variable-mode branch copies enum details but not the target's `cq` flag. Generic substitution creates a fresh variable-mode enum through `EnumOf`, also without carrying the bound type's qualifier. Both turn read-only payloads writable.

Reproduce: `python3 test/bug_hunt_r2/types_calls/check_alias_const.py --goose build-hunt-r2/goose`. `alias_const_enum` and `generic_const_enum` are wrongly accepted (exit 0). The written-const and already-variable-mode alias controls reject the write with `cannot assign through this path (const, or a read-only instantiation...)`. The accepted programs also run and print `2` at `-O0`.

Fix brief: preserve both use-site and resolved type qualifiers when changing enum mode in resolution and substitution. Keep alias and generic cases plus explicit const controls. The fixtures change only integer payloads; no memory-safety claim is made.


## Referenced README section

Adding enum variable mode drops a const qualifier

Severity: medium. Locations: `src/resolve.h:208–214` and `src/typecheck.h:1050`.

An alias `type Frozen = const E` must keep its qualifier when used as `Frozen..`. In `alias_const_enum.goose`, the declaration `var e: Frozen..` permits a write through a reference match binder into its integer payload and prints `2`. Expected: reject that write because `e` has const contents. The otherwise equal `written_const_enum.goose` declares `e: const E..` and receives the required `cannot assign through this path (const, or a read-only instantiation, §9.5)` diagnostic. `alias_const_enum_nomode.goose` puts `..` inside the const alias and also rejects the write.

At `resolve.h:208–214`, the alias use with `..` gets a new enum detail but never takes `target->cq`. The ordinary alias branch at line 220 combines target and use qualifiers. The variable-mode branch retains only the qualifier already on the use node.

The same loss occurs through a generic: `generic_const_enum.goose` calls `change<const E>()`, whose local is `e: T..`. It permits the write and prints `2`. `generic_written_const_enum.goose`, with `e: const T..`, rejects the same write. `SubstRaw` returns a fresh unqualified enum at `typecheck.h:1050`; the outer `Subst` restores only qualifiers written on `T..`, not the qualifier of the type bound to `T`.

Section 3.2 defines aliases as their target type. Section 9.5 says a const value's contents cannot be written and that adding const is implicit but dropping it is not. Adding variable mode changes the enum's representation, not its const qualification.

Fix direction: preserve both the use's qualifier and the resolved alias or generic target's qualifier when adding enum variable mode.


The shared checker also covers R12. It was read with `git show` and was not run. The local `verify.py` selects only the five R11 cases.
