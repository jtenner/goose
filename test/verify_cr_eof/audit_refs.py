#!/usr/bin/env python3
"""Record local and remote-tracking refs before focused execution."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def read_line(source):
    start = source.index(b"GS_API uint8_t gs_os_read_line(gs_rref out) {")
    return source[start:source.index(b"\n}", start) + 2]


master = git("rev-parse", "master").decode().strip()
baseline = read_line(git("show", f"{master}:src/runtime/runtime_os.h"))
embedded_baseline = read_line(git("show", f"{master}:src/runtime_inline.h"))
rows = []
refs = git("for-each-ref", "--format=%(refname) %(objectname)", "refs/heads", "refs/remotes").decode()
for row in refs.splitlines():
    ref, commit = row.split()
    merged = subprocess.run(["git", "merge-base", "--is-ancestor", commit, master], cwd=ROOT).returncode == 0
    record = dict(ref=ref, commit=commit, merged_into_master=merged)
    if not merged:
        function = read_line(git("show", f"{commit}:src/runtime/runtime_os.h"))
        record["read_line_sha256"] = hashlib.sha256(function).hexdigest()
        record["read_line_matches_master"] = function == baseline
        embedded = read_line(git("show", f"{commit}:src/runtime_inline.h"))
        record["embedded_read_line_matches_master"] = embedded == embedded_baseline
        record["embedded_read_line_matches_header"] = embedded == function
        record["builder_helper_header_matches_master"] = git("show", f"{commit}:src/runtime/runtime_ext.h") == git("show", f"{master}:src/runtime/runtime_ext.h")
        record["os_wrapper_matches_master"] = git("show", f"{commit}:stdlib/os.goose") == git("show", f"{master}:stdlib/os.goose")
        record["changed_files"] = git("diff", "--name-only", master, commit, "--", "src/runtime", "src/runtime_inline.h", "stdlib/os.goose").decode().splitlines()
    rows.append(record)
print(json.dumps(dict(master=master, scope="All local and remote-tracking refs in this repository; no remote fetch.", read_line_source=baseline.decode(), refs=rows), indent=2))
