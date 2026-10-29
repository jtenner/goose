# Goose versus Binaryen timing plan, version 1

Owner rescope, 2026-10-28: measure the port at 7c73ed696 against Binaryen 133 only. No new optimization cases. No complete-coverage gate. This replaces the older gate and Starshine comparison in record.md.

Use the exact 69 distinct inputs, hashes, families, and size classes from grid-manifest.json. Admission requires matching input hashes, successful optimizer exit, and wasm-tools all-features validation of both outputs. Keep stderr and exit status for failures. No semantic equivalence claim follows from validation.

Commands: Goose `starshine optimize -O0 --optimize-instructions INPUT -o OUTPUT`; Binaryen `wasm-opt --all-features --optimize-instructions INPUT -o OUTPUT`. Set BINARYEN_CORES=1 and GOMAXPROCS=1. Pin both to CPU 2. Set stack limit to 64 MiB. Use fresh processes, warm filesystem pages, and a 900 second process timeout. Measure complete subprocess wall time. Output hash checks run outside the timer. Goose includes its built-in input and output validation.

After admission, qualify representative workloads on the target host under the coordinator lease before freezing timing. Use alternating GBBG and BGGB blocks, two accepted warmup blocks, ten accepted measured blocks, at most three replacement blocks. Reject blocks on optimizer failure, output hash mismatch, or either same-build later/earlier ratio outside [0.90,1.10]. Keep every attempt. A failed stability gate has no ranked ratio. Module ratio is the median block geometric-mean Goose/Binaryen ratio. Class and family ratios are geometric means of complete module ratios, with module and block sample counts. Do not combine classes into one speed claim.

Record host CPU, kernel, affinity, tool hashes, compiler version, source identity, and active processes. Instabox sensor availability must be checked; do not claim the earlier laptop thermal controls without evidence. Obtain an exclusive coordinator lease before calibration or timing. Do not infer a grant from idle processes. If SSH fails, retain the failure and request resume; do not infer optimizer failure.

Remove each module's temporary outputs after validation or timing. Keep source and tools until evidence is copied locally and checkpointed. Keep all record files. No master landing.

## Frozen after host qualification, 2026-10-29 00:12 UTC

Qualification completed on one admitted module per class, with four fresh processes each. All 20 outputs matched their validated admission hashes. The chosen largest admitted inputs were M023, M059, M033, M029, and M039. Individual process duration ranged from 2.39 ms to 12.44 s. All fit the fixed timeout. The VM has no exposed thermal sensor entries. No laptop thermal policy is claimed. The tiny qualifier showed startup variance; keep the fixed controls and report incomplete cells without ranking. No thresholds or block counts changed.

The coordinator grant is retained in timing-v1/oi-lease-grant.txt. This is round one. At its verdict, a clear loss parks the port; no tuning or second round is authorized here. Per-module outputs are removed after each operation. Qualification is not pooled with measured blocks. The frozen harness is the one saved at f15d7618c; run-tools.sha256 records its transferred hash. The optimizer production source remains 7c73ed696.
