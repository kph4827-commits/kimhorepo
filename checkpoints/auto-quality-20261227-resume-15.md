# quality checkpoint — 2026-12-27 — continuation 15

Previous verified branch head: 83f962424ef1250be641fce20da2e0a694a83c401a7d08c68f09d271c4876ca3

## Implementation

gate reference shot coverage and count distinct failures

Optional maximum unassigned-frame fraction and require-all-shots coverage policy. Count distinct failing assigned frames without double counting timing/pixel/structure. Actual 24-frame video: assigned 12, uncovered 50%, one empty shot; strict policy correctly rejected it despite no assigned quality failures. Coverage is reference-frame count, not continuous duration.

## Verification

Integrated snapshot: 266 tests run; 265 passed, 1 optional OpenCV test skipped. Thirteen new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Add continuous time-gap diagnostics for VFR reference streams and per-shot severity labels.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

