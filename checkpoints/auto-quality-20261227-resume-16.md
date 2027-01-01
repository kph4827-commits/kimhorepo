# quality checkpoint — 2026-12-27 — continuation 16

Previous verified branch head: 633c00dec01345d8998728f35106f4e1c8306d267f1d0c79f1d732ba6c0fd76b

## Implementation

diagnose reference timestamp gaps and shot severity

Optional max reference PTS interval gate with largest gap and total excess; per-shot failed fraction and descriptive severity (high >=25%, low >0 below 25%, pass, unverified). Actual 24-frame encoded video with deliberately inserted 300ms reference gap: largest 341.667ms versus 100ms threshold, exactly 1 excess interval, 241.667ms excess, both shots passed pixel/timing gates but overall gap policy failed as intended. No terminal duration inference or perceptual severity claim.

## Verification

Integrated snapshot: 278 tests run; 277 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Localize reference gaps to shot boundaries and add separately configurable severity threshold.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

