#!/usr/bin/env python3
"""Check Finding 3 with a fixed sequence of real Server::Handle calls.

Exit 1 means stale results were found. Exit 2 means the check is inconclusive.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def messages(data):
    result = []
    while data:
        header, sep, rest = data.partition(b"\r\n\r\n")
        if not sep:
            raise ValueError("incomplete RPC header")
        headers = dict(line.split(b":", 1) for line in header.split(b"\r\n"))
        length = int(headers[b"Content-Length"])
        if len(rest) < length:
            raise ValueError("incomplete RPC body")
        result.append(json.loads(rest[:length]))
        data = rest[length:]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--driver", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    args.evidence.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="goose-f3-") as temp:
        fixture = Path(temp) / "calls.goose"
        # Disk and the first buffer agree. Only didChange changes the buffer.
        fixture.write_text("fn a() -> i64 { 1 }\nfn b() -> i64 { 2 }\n"
                           "fn caller() -> i64 { a() }\n", encoding="utf-8")
        run = subprocess.run([str(args.driver.resolve()), str(repo / "stdlib"), str(fixture)],
                             capture_output=True, check=False, timeout=60)
    (args.evidence / "rpc.stdout").write_bytes(run.stdout)
    (args.evidence / "driver.stderr").write_bytes(run.stderr)
    (args.evidence / "driver.exit").write_text(f"{run.returncode}\n")
    if run.returncode:
        print(f"INCONCLUSIVE: driver exit {run.returncode}")
        print(run.stderr.decode(errors="replace"))
        return 2
    all_messages = messages(run.stdout)
    (args.evidence / "messages.json").write_text(json.dumps(all_messages, indent=2) + "\n")
    replies = {m["id"]: m for m in all_messages if "id" in m}
    if set(replies) != set(range(1, 13)) or any("error" in m for m in replies.values()):
        raise ValueError("missing, unexpected, or failed RPC response")
    diagnostics = [m for m in all_messages if m.get("method") == "textDocument/publishDiagnostics"]
    if len(diagnostics) != 2 or any(m["params"]["diagnostics"] for m in diagnostics):
        raise ValueError("expected two successful analyses without diagnostics")
    for rid in (2, 9):
        if [item["name"] for item in replies[rid]["result"]] != ["caller"]:
            raise ValueError("prepareCallHierarchy did not return caller")

    def names(rid, key):
        calls = replies[rid]["result"]
        if not isinstance(calls, list) or any(not call.get("fromRanges") for call in calls):
            raise ValueError("invalid call groups")
        return [call[key]["name"] for call in calls]

    initial = [names(3, "to"), names(4, "from"), names(5, "from")]
    changed = [names(6, "to"), names(7, "from"), names(8, "from")]
    settled = [names(10, "to"), names(11, "from"), names(12, "from")]
    old = [["a"], ["caller"], []]
    fresh = [["b"], [], ["caller"]]
    print("Order: outgoing(caller), incoming(a), incoming(b)")
    print(f"Initial buffer calls a(): {initial}")
    print(f"Changed buffer calls b(): {changed}; expected {fresh}")
    print(f"After document settlement: {settled}")
    if initial != old or settled != fresh:
        raise ValueError("initial or settled control failed")
    if changed == old:
        print("CONFIRMED: both call-hierarchy methods returned the old graph")
        return 1
    if changed == fresh:
        print("REFUTED: both call-hierarchy methods returned the current graph")
        return 0
    raise ValueError("unexpected mixed call graph")


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        print(f"INCONCLUSIVE: {error}")
        raise SystemExit(2)
