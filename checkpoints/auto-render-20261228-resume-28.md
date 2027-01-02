# render checkpoint — 2026-12-28 — continuation 28

Previous verified branch head: b150d463ebfc387ca14fda74eb9eba6586e54f6b9c40f3e35a54ea37a41ffeec

## Implementation

shortlist budget-constrained benchmark profiles with per-scene evidence

Record per-scene median bytes, MSE, timings and descriptive MAD band. Optional per-scene bytes, MSE and upper-band time budgets in addition to aggregate limits. Pareto shortlist only among eligible profiles; unique recommendation only when exactly one undominated measured candidate and no unknown timing candidates remain. Actual two-profile/two-scene fixture plus deterministic unique/no-match/inconclusive tests. Not a guarantee on future performance or quality. Default MAD timing uncertain for CRF18; CRF28 measured, no unique recommendation certified with uncertain candidate.

## Verification

Integrated snapshot: 364 tests run; 363 passed, 1 optional OpenCV test skipped, zero failures (58.957 seconds). Two additional test methods and expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add a validated optional preference for lowest median bytes or MSE among measured shortlist with explicit ties and no timing-certification overclaim.

