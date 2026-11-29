"""Subprocess checks for the cooperating native signal-handler boundary."""
import os
from pathlib import Path
import shutil

import toolchain as tc


def check_signal_boundary(exe, cc, out, jit):
    """Exercise the separate runtime object, shared runtime, and hosted runtime."""
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fixtures = Path(__file__).resolve().parent / "codegen"
    for suffix in (".src", ".build", "_adapter.h", "_host.c"):
        name = "signal_boundary" + suffix
        shutil.copyfile(fixtures / name, out / name)
    shutil.copytree(fixtures / "signal_native", out / "signal_native", dirs_exist_ok=True)

    source = out / "signal_boundary.src"
    options = ["-O2", "--callback-extern", "signal_bridge", "--callback-extern", "signal_nested_bridge"]
    native = out / "signal-boundary"
    shared = out / "libsignal-boundary.so"
    header = out / "signal_boundary_exports.h"
    host = out / "signal-boundary-host"
    env = {**os.environ, "GOOSE_TEST_SIGNAL_STREAM": str(out / "buffered-stream")}
    cases = []

    def checked(argv):
        code, stdout, stderr = tc.run_capture(argv, cwd=out, env=env, timeout=60)
        assert code == 0, (argv, code, stdout, stderr)

    def run(label, argv, output=None):
        stream = Path(env["GOOSE_TEST_SIGNAL_STREAM"])
        stream.unlink(missing_ok=True)
        code, stdout, stderr = tc.run_capture(argv, cwd=out, env=env, timeout=30)
        if output is None:
            assert (code, stdout, stderr) == (125, "", ""), (label, code, stdout, stderr)
            assert stream.read_bytes() == b"", label + " flushed the native stream"
        else:
            # The first TinyCC run may also report building its C sidecar.
            assert (code, stdout) == (0, output + "\n"), (label, code, stdout, stderr)
            assert stderr in ("", "building the package signal_native's C\n"), (label, stderr)
        cases.append(label)

    checked([exe, "build", "--cc", cc.cc, *options, "-o", native, source])
    for mode, output in (("normal", "resumed callbacks and pending return"),
                         ("selected", None), ("nested", None)):
        run("native signal boundary " + mode, [native, mode], output)

    checked([exe, "build", "--cc", cc.cc, "--shared", *options, "--header", header,
             "-o", shared, source])
    ok, detail = cc.compile([out / "signal_boundary_host.c", shared], host, opt=2,
                            strict_decls=True, extra=["-Wl,-z,now"])
    assert ok, detail
    for mode, output in (("normal", "resumed idle exports"), ("isolation", "thread isolation"),
                         ("idle", None), ("early", None)):
        run("shared host signal boundary " + mode, [host, mode], output)

    if jit:
        for mode, output in (("normal", "resumed callbacks and pending return"),
                             ("selected", None), ("nested", None)):
            run("TinyCC signal boundary " + mode, [exe, "run", *options, source, "--", mode], output)
    return cases
