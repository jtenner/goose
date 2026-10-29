# Goose R2 measurements

Status: R5 sampling in progress. The first partial attempt stopped at a start gate when new Doom builds appeared. That attempt has no complete round or verdict and is excluded from the restart. All other items remain unmeasured.

Source handoff: `9f5c5c89cf24793ae76ba5e082432a3da304fe84:docs/goose-r2-fix-wave.md`. All 12 exact heads and baseline ancestry were checked. Original source reports are retained per item.

The user grants this work the single laptop lease. Local execution is in the Podman container on the Ryzen 7 8845HS laptop. The host k10temp Tctl sensor is readable at `/sys/class/hwmon/hwmon8/temp1_input`; its label and device name are checked before each sample. SSH rejects the current key and Desktop Commander is offline. Those remote failures do not prevent local execution.

The prior campaign ledger is `/home/dev/Projects/starshine-goose-campaign-20261023/performance-lock.json`. Its current owner and reservation are null, and all old leases are complete. The last Binaryen comparison lease is RELEASED. Snapshots are in `r2-measurements/access/`. Laptop quiet-window acknowledgements are retained from OI, Slipstream box work, and Doom. Each reports active 0, queued 0, unreaped 0 and holds new laptop work until WINDOW CLOSED.

Ratio is candidate / baseline. Less than 1 is faster. A blank verdict means unmeasured, not neutral. All fixes remain on their branches. Nothing is landed or pushed.

| ID | Branch | Full head | Baseline | State | Verdict | Ratio, 95% CI | Record | Landing recommendation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R5 | `fix/goose-r2-r5` | `3e7a2ba5c14559e2dc2cc0ca9d6f4ace2bc5400f` | `3ef85aa33971632971c80665f4b3dca7d4131dbc` | UNMEASURED | | unavailable | [record](r2-measurements/R5/fix-report.md) | Wait for measurement. |
| R9 | `fix/goose-r2-r9` | `d2347a9070f2c9097bd7ca8b812e16778c140a48` | `3ef85aa33971632971c80665f4b3dca7d4131dbc` | UNMEASURED | | unavailable | [record](r2-measurements/R9/fix-report.md) | Wait for measurement. |
| R11 | `fix/goose-r2-r11` | `b3565fb3b9594683df90ac0147a09e29fbdfe6d0` | `3ef85aa33971632971c80665f4b3dca7d4131dbc` | UNMEASURED | | unavailable | [record](r2-measurements/R11/fix-report.md) | Wait for measurement. |
| R12 | `fix/goose-r2-r12` | `0be7c226df0b418b91a512103ddafead8e9fb558` | `3ef85aa33971632971c80665f4b3dca7d4131dbc` | UNMEASURED | | unavailable | [record](r2-measurements/R12/fix-report.md) | Wait for measurement. |
| R7 | `fix/goose-r2-r7` | `4e1b9e5ea438d81a50893e567f0bf0259fb522fe` | `3ef85aa33971632971c80665f4b3dca7d4131dbc` | UNMEASURED | | unavailable | [record](r2-measurements/R7/fix-report.md) | Wait for measurement. |
| R6 | `fix/goose-r2-r6` | `fc7ce065a9e1baca023bea6810b246f5e4b96b7d` | `3ef85aa33971632971c80665f4b3dca7d4131dbc` | UNMEASURED | | unavailable | [record](r2-measurements/R6/fix-report.md) | Wait for measurement. |
| R3 | `fix/goose-r2-r3` | `4158ce65cb63efe8f57febfe6ecfa4ce022aa17b` | `3ef85aa33971632971c80665f4b3dca7d4131dbc` | UNMEASURED | | unavailable | [record](r2-measurements/R3/fix-report.md) | Wait for measurement. |
| R4 | `fix/goose-r2-r4` | `636fd5445715827b6795b4414b1b8ab28487b72b` | `3ef85aa33971632971c80665f4b3dca7d4131dbc` | UNMEASURED | | unavailable | [record](r2-measurements/R4/fix-report.md) | Wait for measurement. |
| R1 | `fix/goose-r2-r1` | `dd8c82c55e65706e5f3d54f0befc57a4dbd8a129` | `67ad0726167292029f3dce9c28e370db48e625cc` | UNMEASURED | | unavailable | [record](r2-measurements/R1/fix-report.md) | Wait for measurement. |
| R2 | `fix/goose-r2-r2` | `e63e314fd468962a054050c67462a61fc92628bd` | `67ad0726167292029f3dce9c28e370db48e625cc` | UNMEASURED | | unavailable | [record](r2-measurements/R2/fix-report.md) | Wait for measurement. |
| R10 | `fix/goose-r2-r10` | `db99287e9f09314e1c08a1c8fae39e0d747a6eed` | `67ad0726167292029f3dce9c28e370db48e625cc` | UNMEASURED | | unavailable | [record](r2-measurements/R10/fix-report.md) | Wait for measurement. |
| R8 | `fix/goose-r2-r8` | `276bfa4b6ea0e83b9bd9c916a25a8815f98f0673` | `67ad0726167292029f3dce9c28e370db48e625cc` | UNMEASURED | | unavailable | [record](r2-measurements/R8/fix-report.md) | Wait for measurement. |
