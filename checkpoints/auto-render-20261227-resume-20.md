# render checkpoint — 2026-12-27 — continuation 20

Previous verified branch head: bf20599f1d56f262cf93ffe02047d2f34c7ebdf5a29f804b012638676ebcc5be

## Implementation

expose bounded stable benchmark CLI

Deterministic moving-box fixture, bounded dimensions/frames/trials/suites, configurable MAD threshold and between-suite time budget. Exit 0 stable, 3 inconclusive, 2 error; no performance-regression claim. Actual 3 encodes (16x16, 2 frames per trial): relative MAD 0.009223, elapsed 0.584s under smoke limit 1.0.

## Verification

Integrated snapshot: 321 tests run; 320 passed, 1 optional OpenCV test skipped. Ten new tests. Actual local encoding smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add CLI baseline-report comparison, explicit regression exit code, and caller-provided scene manifest with bounded local input validation.

