# render checkpoint — 2026-12-27 — continuation 15

Previous verified branch head: 8273b7b7ee540f49d0f73cb20cc0ef15db86f8674019c792676fa5ff8788f7a3

## Implementation

build compatible historical median benchmark baselines

Build a median-of-medians baseline from 3–100 reports with equal host metadata, scene/profile sets and input identities. Actual 8 encodes (3 historical reports plus current, 2 repetitions each): historical median 0.101536s, current -12.29%, unchanged size/MSE, 100% time tolerance for smoke; deliberately tripled time detected by default gate. No claim of hardware equivalence or general speedup.

## Verification

Integrated snapshot: 266 tests run; 265 passed, 1 optional OpenCV test skipped. Thirteen new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Add richer CPU affinity/load metadata and an explicit comparison noise policy.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

