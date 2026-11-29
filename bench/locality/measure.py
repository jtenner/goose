#!/usr/bin/env python3
"""Reproducible synthetic locality and native page measurements on Linux."""
import argparse
import itertools
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile
import time

NATIVE = r"""
#define _GNU_SOURCE
#include <link.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

uint64_t clock_ns(void) {
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &now)) abort();
    return (uint64_t)now.tv_sec * 1000000000 + now.tv_nsec;
}

uint64_t peak_rss_kib(void) {
    FILE *file = fopen("/proc/self/status", "r");
    if (!file) abort();
    char line[256];
    unsigned long long peak = 0;
    while (fgets(line, sizeof line, file))
        if (sscanf(line, "VmHWM: %llu kB", &peak) == 1) break;
    fclose(file);
    return peak;
}

uint64_t resident_pages(uint64_t address, uint64_t bytes) {
    size_t page = (size_t)sysconf(_SC_PAGESIZE), count = bytes / page;
    unsigned char *resident = malloc(count);
    if (!resident || mincore((void *)(uintptr_t)address, bytes, resident)) abort();
    size_t total = 0;
    for (size_t n = 0; n < count; n++) total += resident[n] & 1;
    free(resident);
    return total;
}

uint64_t code_resident_pages(uint64_t static_base, uint64_t bytes) {
    if (static_base) return resident_pages(static_base, bytes);
    FILE *file = fopen("/proc/self/maps", "r");
    if (!file) abort();
    char line[512], permissions[5], path[128];
    unsigned long long first, last, inode;
    uintptr_t anonymous_code = 0;
    while (fgets(line, sizeof line, file)) {
        if (sscanf(line, "%llx-%llx %4s %*x %*x:%*x %llu %127s",
                   &first, &last, permissions, &inode, path) != 4) continue;
        if (!inode && permissions[0] == 'r' && permissions[1] == '-' &&
            permissions[2] == 'x' && last - first == bytes) {
            if (anonymous_code) abort();
            anonymous_code = (uintptr_t)first;
        }
    }
    fclose(file);
    if (!anonymous_code) abort();
    return resident_pages(anonymous_code, bytes);
}

static int executable_base(struct dl_phdr_info *image, size_t size, void *out) {
    (void)size;
    if (image->dlpi_name[0]) return 0;
    *(uintptr_t *)out = image->dlpi_addr;
    return 1;
}

uint64_t template_resident_pages(void) {
    const char *offset = getenv("GOOSE_LOCALITY_TEMPLATE");
    if (!offset) return 0;
    uintptr_t base;
    if (!dl_iterate_phdr(executable_base, &base)) abort();
    uint64_t page = (uint64_t)sysconf(_SC_PAGESIZE);
    uint64_t address = base + strtoull(offset, NULL, 16);
    return resident_pages(address - address % page, page);
}
"""

KERNEL = """
locality_config("kernel", 64, PAGE_BYTES, PAGE_BYTES);
locality_place("kernel", "step", 0, 1, RESIDUE, -1);

locality_member("kernel") fn step(x: u64) -> u64 {
    var n = x;
    n ^= n >> 12;
    n ^= n << 25;
    n ^= n >> 27;
    n * 0x2545f4914f6cdd1d
}
fn kernel(rounds: i64, seed: u64) -> u64 {
    var state = seed;
    for i in rounds { state = step(state); }
    state
}

extern fn clock_ns() -> u64;
extern fn peak_rss_kib() -> u64;
extern fn code_resident_pages(static_base: u64, bytes: u64) -> u64;
extern fn template_resident_pages() -> u64;
fn main() {
    let warmed = kernel(1000000, 11);
    let start = clock_ns();
    let checksum = kernel(20000000, warmed);
    let elapsed = clock_ns() - start;
    let peak = peak_rss_kib();
    let resident = code_resident_pages(unsafe_locality_base("kernel"), page_size());
    print(elapsed, " ", checksum, " ", peak, " ", resident, " ", template_resident_pages());
}
"""

PAGES = """
import memory;
extern fn resident_pages(address: u64, bytes: u64) -> u64;
extern fn peak_rss_kib() -> u64;
fn main() {
    let page = page_size();
    let owner, ok = page_reserve(65536);
    assert(ok);
    let base = unsafe_page_address(owner, 0);
    let length = shared_size(owner);
    let reserved = resident_pages(base, length);
    assert(page_commit(owner, 0, 4096, "ReadWrite"));
    let committed = resident_pages(base, length);
    assert(memory::with_write_view<u8>(owner, 0, page * 4096) { data =>
        for i in 4096 { data[i * (page as i64)] = 1; }
    });
    let touched = resident_pages(base, length);
    let peak = peak_rss_kib();
    assert(page_decommit(owner, 0, 4096));
    let discarded = resident_pages(base, length);
    assert(shared_close(owner));
    print(length, " ", reserved, " ", committed, " ", touched, " ", discarded, " ", peak);
}
"""


def run(args, **kwargs):
    result = subprocess.run(args, text=True, capture_output=True, check=False, **kwargs)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result.stdout


def measure(exe, cc, samples, cpu, path):
    page = os.sysconf("SC_PAGE_SIZE")
    warmup = path / "warm-runtime.goose"
    warmup.write_text("fn main() {}\n")
    run([exe, "build", "--cc", cc, "-o", path / "warm-runtime", warmup])
    (path / "adapter.c").write_text(NATIVE)
    programs = {}
    template_offset = None
    for key, mode, residue, source in (
            ("static_0", "static", 0, KERNEL),
            ("static_48", "static", 48, KERNEL),
            ("mapped_48", "mapped", 48, KERNEL),
            ("pages", None, 0, PAGES)):
        loc = path / (key + ".goose")
        loc.write_text(source.replace("PAGE_BYTES", str(page)).replace("RESIDUE", str(residue)))
        loc.with_suffix(".build").write_text('c_sources = ["adapter.c"];\n')
        binary = path / key
        options = [f"--locality={mode}"] if mode else []
        start = time.monotonic_ns()
        run([exe, "build", "--cc", cc, *options, "-O2", "-o", binary, loc])
        build_ns = time.monotonic_ns() - start
        record = {"build_ns": build_ns, "executable_file_bytes": binary.stat().st_size}
        if mode:
            manifest = json.loads((path / (key + ".locality.json")).read_text())["groups"][0]
            for item in ("payload_bytes", "padding_bytes", "page_rounding_bytes", "mapped_size",
                         "relocation_metadata_bytes", "image_identity"):
                record[item] = manifest[item]
            record["template_code_bytes"] = sum(
                m["size"] for m in manifest["members"] if m["kind"] == "function"
            ) if mode == "mapped" else 0
            record["samples"] = []
            if mode == "mapped":
                template_offset, = (line.split()[0] for line in run(["nm", binary]).splitlines()
                                    if line.endswith(" gs_lg_6b65726e656c_bytes_0"))
        programs[key] = record
    keys = [key for key in programs if key != "pages"]
    checksums = set()
    for sample in range(samples):
        # Rotate the order so each mode occupies every position.
        for key in itertools.islice(itertools.cycle(keys), sample % len(keys), sample % len(keys) + len(keys)):
            env = dict(os.environ)
            env.pop("GOOSE_LOCALITY_TEMPLATE", None)
            if key.startswith("mapped"):
                env["GOOSE_LOCALITY_TEMPLATE"] = template_offset
            elapsed, checksum, peak, executable, template = map(
                int, run(["taskset", "-c", str(cpu), path / key], env=env).split()
            )
            programs[key]["samples"].append({"ns": elapsed, "peak_rss_kib": peak,
                "resident_executable_pages": executable, "resident_template_pages": template})
            checksums.add(checksum)
    if len(checksums) != 1:
        raise RuntimeError(f"unequal kernel checksums: {checksums}")
    for key in keys:
        record = programs[key]
        record["median_ns"] = statistics.median(s["ns"] for s in record["samples"])
        record["median_peak_rss_kib"] = statistics.median(s["peak_rss_kib"] for s in record["samples"])
    keys = ("reserved_bytes", "resident_after_reserve", "resident_after_commit",
            "resident_after_touch", "resident_after_decommit", "peak_rss_kib")
    programs["pages"].update(zip(keys, map(int, run(["taskset", "-c", str(cpu), path / "pages"]).split())))
    with open("/proc/cpuinfo") as cpuinfo:
        model = next(line.partition(":")[2].strip() for line in cpuinfo if line.startswith("model name"))
    return {"platform": platform.platform(), "cpu_model": model, "cpu": cpu,
            "compiler": run([cc, "--version"]).splitlines()[0], "page_size": page,
            "kernel_iterations": 20000000, "checksum": checksums.pop(), "programs": programs}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", default="goose++")
    parser.add_argument("--cc", default="gcc")
    parser.add_argument("--samples", type=int, default=9)
    parser.add_argument("--cpu", type=int, default=min(os.sched_getaffinity(0)))
    args = parser.parse_args()
    if args.samples <= 0:
        parser.error("--samples must be positive")
    with tempfile.TemporaryDirectory(prefix="goose-locality-bench-") as directory:
        print(json.dumps(measure(args.exe, args.cc, args.samples, args.cpu, Path(directory)), indent=2))
