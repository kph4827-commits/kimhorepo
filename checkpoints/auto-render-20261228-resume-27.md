# render checkpoint — 2026-12-28 — continuation 27

Previous verified branch head: 7ef57589e5ca277d600bf4c5ba40fce3fc2a42706bcc981654057b396edfc408

## Implementation

filter benchmark profile candidates with measurable resource budgets

Optional total median output-byte, weighted RGB MSE and conservative upper-MAD time budgets. Explicit eligible/rejected/unverified and no-match status; noisy timings cannot be certified even if byte/quality limits pass. CLI budgets and exit code 4 when no candidate meets budget; matching actual two-profile encoding fixture and synthetic unknown timing, exact limit and invalid-policy checks. Actual default MAD threshold .1 left both profiles timing-inconclusive (0.159 s / 3033 B and 0.160 s / 3161 B); looser test policy max MAD 1 exercised eligible/no-match; no performance superiority claim.

## Verification

Integrated snapshot: 362 tests run; 361 passed, 1 optional OpenCV test skipped, zero failures (58.925 seconds). Three additional test methods and expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Export a budget-constrained Pareto shortlist with per-scene budget detail and reproducible recommended profile only if unique; user chooses quality/speed priorities.

