# Call hierarchy verification

This check uses unchanged compiler source and its normal dependencies. The
driver includes `src/main.cpp` with its command-line entry point renamed.
It calls the real request handlers in a fixed order. It starts no transport
reader thread and uses no sleep, timing assertion, or benchmark.

Build and run from the repository root:

```sh
cmake -S . -B build-verify-call-hierarchy-root -G Ninja \
  -DCMAKE_PROJECT_goose_INCLUDE="$PWD/test/verify_call_hierarchy/driver.cmake" \
  -DCMAKE_BUILD_TYPE=Debug -DCMAKE_C_FLAGS_DEBUG='-O0 -g0' \
  -DCMAKE_CXX_FLAGS_DEBUG='-O0 -g0' -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
cmake --build build-verify-call-hierarchy-root --target goose --parallel 1
python3 test/verify_call_hierarchy/check.py \
  --driver build-verify-call-hierarchy-root/goose \
  --evidence test/verify_call_hierarchy/evidence
```

Exit 1 means the bug is present. Exit 0 means that all responses used the
current call graph. Exit 2 means that setup or a control failed. The 60-second
subprocess timeout is a hang guard; it is not a performance measurement.

The sequence is valid when messages are queued together. `Transport::Pop`
returns a queued message even when analysis is due. `Server::Run` continues
after each handled message. Thus no analysis runs between these adjacent
handler calls unless the request itself calls `Workspace::Settle`.

The test keeps all function names and positions fixed. It saves real prepared
items before the edit and reuses them. Both source versions must analyze
without diagnostics. A later document request must replace the analysis and
produce the current graph with the same saved items. This control rules out
bad source, invalid item positions, and a stale item as alternative causes.

The check does not drive stdin framing or test a client-specific request
schedule. It establishes one possible queued-message order through the real
handlers. The source trace establishes that the server can execute that order.
