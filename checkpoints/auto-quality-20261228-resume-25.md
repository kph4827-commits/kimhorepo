# quality checkpoint — 2026-12-28 — continuation 25

Previous verified branch head: a92e4a09bcdfcbead00b2e383586d437baba8a8b53bf9e5ec48b172a9e0f95c0

## Implementation

add batch QA CLI with report provenance and explicit exits

Atomic batch output carries SHA256 of manifest and exact bytes of successfully compared input reports, shot metric regression counts. CLI exit precedence measured failure 4, invalid 2, incomplete 3, all pass 0; actual mixed local encoding cases and all exit statuses validated. Invalid threshold preserves output.

## Verification

Integrated snapshot: 356 tests run; 355 passed, 1 optional OpenCV test skipped, zero failures (59.901 seconds). Four additional test methods plus expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add bounded batch manifest discovery from named baseline/current directories with collision-safe matching and deterministic ordering.

