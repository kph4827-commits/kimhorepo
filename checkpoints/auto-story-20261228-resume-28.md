# story checkpoint — 2026-12-28 — continuation 28

Previous verified branch head: 27570eb82ecde9079c0b8fd6e4ca11e2d426bb0736e5f6d5d0c7f7379bf75c4b

## Implementation

apply per-cue level drift thresholds and prioritize actionable changes

Stable cue-index thresholds via API and repeatable CLI index=db overrides; reject unknown or duplicate indices and incomplete override coverage without global default. Nonpassing drift items prioritized by dimensionless threshold ratio, unmeasured last; preserve global policy, same-source identity and status semantics. Actual story report plus injected 2 dB drift checked at 1 and 3 dB per-cue limits.

## Verification

Integrated snapshot: 364 tests run; 363 passed, 1 optional OpenCV test skipped, zero failures (58.957 seconds). Two additional test methods and expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add an atomic compact cue drift review report filtered to actionable metrics and stable cue times, with no transcript disclosure.

