# Review responses

The parent checked each review concern against the source or saved evidence.

- Unexpected Python exceptions: confirmed test error path. The checker now
  catches `Exception` and exits 2. The focused run was repeated successfully
  after this correction; it still detects the stale graph.
- Server request IDs treated as reply IDs: not triggered. The client declares
  no refresh capabilities, and the 12 recorded messages with IDs are responses.
- Prepared items made through the feature function: valid. This is the same
  function used by the RPC handler. Both prepared caller responses name
  `caller`; the saved items work before the edit and after settlement.
- Exactly two diagnostics messages: verified in the raw and decoded evidence.
  Both have empty diagnostics. Thus this fixture satisfies the control.
- Driver state lines not asserted in Python: the response-content controls
  establish the result. The saved driver lines independently show retained,
  dirty analysis followed by a clean replacement.
- One-root and stable-position scope: accepted and stated in the report.
  No claim about all clients, moved item positions, or request frequency is made.
- Initial nested CMake wrapper: replaced with a repository-root project hook.
  The follow-up review inspected that hook and the successful compile commands.
- Old checkpoint label: corrected to the working test/evidence checkpoint.
  The test files were compared with that commit, and all hashes were verified.
- Raw protocol line ends: a test-local Git attribute now preserves the exact
  bytes. The parent compared the Git index with the capture. The SHA-256 is in
  the build identity and integrity record.
- Old analysis after parse failure and saved items that move after an edit:
  separate behaviors, outside this finding. Both fixture versions analyze
  successfully, and their function positions are identical.

No product change was made for any review concern.
