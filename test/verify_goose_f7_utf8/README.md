# Finding 7 verification

CONFIRMED: `each_utf8` accepts an invalid continuation byte and consumes valid ASCII.

## Source and branch check

Current local master and reviewed baseline: `ad75c5af7afdd589a9ba215e9e04ac9b01f24505`.
Hunt report and original checker: `hunt/astra-goose-r1` at `f536e0b5ba832e03d8f90d82d6db1738a68bfa5f`.
Read Finding 7 and its standard-library evidence before verification. The hunt report warns that its prebuilt executable had an unknown build commit. This verification uses a new compiler build from unchanged master source.

`branch_scan.json` records every local and remote-tracking branch ref before test execution. All unmerged tips have the same `each_utf8` body as master. No commit outside master in these refs changes `stdlib/std.goose`, checked with:

```sh
git log --all --not ad75c5af7afdd589a9ba215e9e04ac9b01f24505 --format='%H %s' -- stdlib/std.goose
```

The result was empty. No unlanded covering fix was found. This check covers refs present in this repository; no network fetch was made.

## Source trace

The documented contract at `docs/stdlib.md:348` says malformed bytes give `0xFFFD`. The same contract appears at `stdlib/std.goose:1368`.

For `[0xC2, 0x41]`, the condition at `stdlib/std.goose:1377` checks the lead byte range and input length. It does not check the continuation byte. Line 1378 calculates `((0xC2 & 0x1F) << 6) | (0x41 & 0x3F)`, which equals `129`. Line 1379 sets `n = 2`. The callback at line 1389 receives `129`; line 1390 advances past both bytes. Expected callbacks are `[65533, 65]`.

For the valid control `[0xC2, 0xA2]`, the same expression gives `162`, as required. Source and documentation excerpts are saved beside this report. The three-byte and four-byte branches are not part of this focused execution.

## Focused execution

`utf8_replacement.goose` is copied unchanged from the hunt branch. `check_utf8.py` runs only that fixture and omits the unrelated float-format and line-input checks from the original `check_stdlib.py`.

Commands:

```sh
cmake -S . -B build-verify-f7 -G Ninja -DCMAKE_BUILD_TYPE=Debug -DCMAKE_CXX_FLAGS_DEBUG='-O0 -g0' -DCMAKE_C_FLAGS_DEBUG='-O0 -g0' -DGOOSE_BUILTIN_LIBS=
nice -n 10 cmake --build build-verify-f7 --target goose --parallel 1
python3 test/verify_goose_f7_utf8/check_utf8.py --goose build-verify-f7/goose
```

Configuration and build each returned 0. The build used one job, lower scheduling priority, no built-in packages, and `-O0 -g0`. Product source has no diff from master. Exact source tree, compiler versions, build commands, and binary SHA-256 are in `build_identity.json`; raw build output is in `configure.log` and `build.log`.

The focused run explicitly imports this worktree's `stdlib` directory. Result:

```text
compiler exit: 0
expected callbacks: ['65533', '65', '162']
actual callbacks: ['129', '162']
valid control: PASS
malformed continuation: FAIL
```

The checker returned 1 by design because the defect is present. Raw output and status are in `focused-check.txt` and `check-status.txt`.

## Independent review

Claude Code Opus, high effort, completed a read-only source review with exit 0. It inspected the scope, fixture, source and documentation excerpts, and the matching worktree source ranges. It confirmed the exact two-byte defect and valid control. It did not inspect build logs or executable output; those were outside its source-only scope. Its report, stderr, exit status, command, and scope are saved as `claude-*` files.

The parent independently checked its calculation against the source and new-build output. Claude noted that it could not read the baseline commit directly with its allowed tools. The saved excerpts were read with `git show` at the exact master commit; `build_identity.json` records an empty product diff. Broader decoder risks in Claude's report are not additional verified findings here. No authentication failure or denied required read was reported.

## Checkpoints and limits

Test fixture, checker, branch audit, and scope checkpoint: `53e5ce71412a18b71f96075f9f5a46c0a92e565c`. This report and its build, execution, and review evidence form the next checkpoint. The final response gives that checkpoint's exact head commit, which cannot be embedded in its own contents.

No product fix was made. No full test suite, benchmark, timing test, or performance measurement was run.

Verdict: CONFIRMED.
Branch: `verify/goose-f7-utf8`.
Head commit: this evidence checkpoint; resolve with `git rev-parse HEAD` on the branch.
