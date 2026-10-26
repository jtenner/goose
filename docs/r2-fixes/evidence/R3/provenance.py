#!/usr/bin/env python3
"""Record source, configuration, and executable identity for R3 checks."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[4]
out = Path(__file__).resolve().parent
exe = root / "build-r2-r3" / "goose"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


record = {
    "head": git("rev-parse", "HEAD"),
    "master": git("rev-parse", "master"),
    "product_trees": {p: git("rev-parse", "HEAD:" + p)
                      for p in ("src", "stdlib", "third_party", "cmake", "CMakeLists.txt")},
    "product_status": git("status", "--porcelain", "--", "src", "stdlib", "third_party",
                          "cmake", "CMakeLists.txt"),
    "binary_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
    "version": (root / "build-r2-r3/version/goose_version.h").read_text(),
    "config": [line for line in (root / "build-r2-r3/CMakeCache.txt").read_text().splitlines()
               if line.startswith(("CMAKE_BUILD_TYPE:", "CMAKE_CXX_FLAGS", "CMAKE_C_FLAGS",
                                   "CMAKE_CXX_COMPILER:", "CMAKE_C_COMPILER:",
                                   "GOOSE_BUILTIN_LIBS:", "GOOSE_VERSION:", "CMAKE_GENERATOR:"))],
}
(out / (sys.argv[1] + ".json")).write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record, indent=2))
