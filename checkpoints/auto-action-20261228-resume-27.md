# action checkpoint — 2026-12-28 — continuation 27

Previous verified branch head: 1d588efec2ea482d91cc72bfb43bb852a217605a62e8b3752a766408b2e290d7

## Implementation

verify sampled duel frame and contact presentation timestamps

Bounded ffprobe presentation metadata probe for preview; compare actual PTS against zero-based 24 fps schedule and nearest requested contact sample against scripted contact time. Optional sample/contact timing thresholds, count mismatch and missing metadata inconclusive, measured offsets or nonmonotonic timing fail. Real dual preview render with 1 ms frame and 23 ms contact policies; synthetic shifted/missing/count mismatch checks. This is timestamp and image fidelity, not independent audio or choreography validation. Actual two previews passed; 8 samples each and two contacts per preview, regional maxima 7.908/7.350.

## Verification

Integrated snapshot: 362 tests run; 361 passed, 1 optional OpenCV test skipped, zero failures (58.925 seconds). Three additional test methods and expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Measure decoded audio impulse onset around scripted contact, distinguish silence/missing from mismatch, validate cross-modal contact A/V synchronization on original effects.

