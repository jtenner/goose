# Native locality and page measurements

The synthetic benchmark ran on an AMD Ryzen 7 8845HS, pinned to logical CPU
0, with GCC 16.2.1 on Linux x86-64. The kernel runs 20 million calls to the
same 45-byte grouped function. Each fresh process warms up for one million
calls before timing. The harness rotates execution order over nine runs
per mode and checks the final checksum, `17492163139152120503`, in every run.
An initial attempt to place the loop body at residue 48 was rejected because
its native section required 64-byte alignment. The timed variant places the
called function, whose native alignment permits both residues.

| Mode | Entry residue | Median kernel (ms) | Min–max (ms) | Median peak RSS (KiB) | Build wall (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Static | 0 | 36.755 | 36.027–38.199 | 2,496 | 165.9 |
| Static | 48 | 36.742 | 36.430–39.848 | 2,420 | 173.8 |
| Mapped | 48 | 37.278 | 36.941–39.418 | 2,516 | 166.4 |

The synthetic kernel's timing ranges overlap. The static median at residue
48 changed by -0.03% from residue 0. The mapped median changed by
+1.46% from static at the same residue. Each mapped iteration
uses a host-indirect call. These runs do not establish a performance gain
or predict an application workload. Build wall values are single
observations from a warm runtime cache. In the preceding cold-cache run,
the first build took 1,414.6 ms and included compilation of the runtime.

| Mode | Native payload (bytes) | Explicit padding (bytes) | Page rounding (bytes) | Mapped extent (bytes) | Packaged duplicate code (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Static, residue 0 | 45 | 0 | 4,051 | 4,096 | 0 |
| Static, residue 48 | 45 | 48 | 4,003 | 4,096 | 0 |
| Mapped, residue 48 | 45 | 48 | 4,003 | 4,096 | 45 |

The three kernels have zero relocation metadata. Linux `mincore` found one
resident executable page in each run and one resident file-backed template
page in each mapped run. The template contains the 45 code bytes and can
share its page with other read-only data. The static binaries measured
126,184 bytes each and the mapped binary measured
122,160 bytes. The [lane example](../../samples/locality/main.goose)
uses five native relocations and two mapped import stubs. Its mapped
relocation and stub records occupy 192 bytes by ELF symbol sizes.
Its static payload measures 121 bytes and mapped payload measures 153 bytes,
including the 32-byte stub payload. Both cover three protection pages.

A separate page test reserved 268,435,456 bytes, then committed 4,096
pages. Linux `mincore` reported zero resident pages in the mapping after
reserve and after commit, 4,096 resident pages after touching one byte per
committed page, and zero after decommit. The measured process peak RSS was
18,856 KiB. The reservation also allocated a 65,536-byte permission
bitmap, subject to demand paging and allocator overhead.

Reproduce the tests with the fork's built compiler on `PATH`.

```sh
python3 bench/locality/measure.py --exe goose++ --cc gcc --samples 9 --cpu 0
```

This experiment used a short synthetic function. Slipstream's actual SIMD
chain and representative workloads need their own controlled acquisition.
