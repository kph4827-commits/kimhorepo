# quality checkpoint — 2026-12-27 — continuation 17

Previous verified branch head: 4e164dbcbe8c3a10ad49d10e197a2479c96ffb336d84e7d80b82e75218050681

## Implementation

localize reference PTS excess to shot windows

Distribute only the interval excess beyond configured threshold across overlapping shot windows; count gap intersections and unassigned excess; customizable high failure fraction. Actual 24-frame video with injected 300ms reference discontinuity: 241.667ms excess split 91.667ms into first shot and 150ms into second, both flagged high. One interval may affect multiple shots; no last frame duration inferred.

## Verification

Integrated snapshot: 290 tests run; 289 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Add compact timeline diagnostic for gap endpoints and unassigned ranges.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

