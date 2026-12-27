# recovery checkpoint — 2026-12-27 — continuation 20

Previous verified branch head: 24af998cb3737f3d9d589f8caa52f39f64f766a96bb0fc55564021a4116f8f40

## Implementation

add explicit directory-scoped attempt-log cleanup

Plans now carry file identity and content hash. Read-only default, POSIX dir-relative no-follow opens, unchanged finalized log revalidation, explicit apply plus caller-guaranteed exclusive access. Synthetic temporary test only: removed one eligible log, skipped changed log, preserved active log and symlink target. No user or production log deletion. Not race-safe with concurrent mutators; non-POSIX unsupported.

## Verification

Integrated snapshot: 321 tests run; 320 passed, 1 optional OpenCV test skipped. Ten new tests. Actual local encoding smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Integrate dry-run retention diagnostics into retry workflow without deleting logs; document exclusive-access maintenance procedure.

