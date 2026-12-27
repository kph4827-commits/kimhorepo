# quality checkpoint — 2026-12-27 — continuation 19

Previous verified branch head: bfed2d474d797e333b61dc5a38388fa1d65172376a4456ef1905c1969415edd8

## Implementation

export versioned decoded QA timeline reports

Atomic JSON export from actual timed frame comparison, ordered shot timeline, severity counts, coverage, reference gap details, source alias protection. Actual 3-frame video with injected pixel error: one passed shot, one high-failure shot, one unverified empty shot. Prior report retained on comparison error.

## Verification

Integrated snapshot: 311 tests run; 310 passed, 1 optional OpenCV test skipped. Nine new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add bounded report comparison to identify newly failed or unverified shots between compatible runs.

