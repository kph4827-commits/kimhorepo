# render checkpoint — 2026-12-28 — continuation 25

Previous verified branch head: 9394582c65a0e6f3a38fe94056f4152413419af5c4548dffeabbdd08db3fe575

## Implementation

rank matched benchmark profiles with conservative timing bands

Compare complete scene/profile matrix with matching input geometry, hashes and repetitions. Sum per-scene medians, pixel-weighted RGB MSE, descriptive MAD bands; conservative Pareto dominance only when measured timing bands do not overlap. Noise/unknown timing retained as inconclusive; no statistical confidence or perceptual quality claim. Real two-scene two-profile three-repeat encoding and synthetic dominance/noise checks. Observed CRF18 ultrafast 0.163 s / 3033 B / MSE 2.260; CRF28 fast 0.151 s / 3161 B / MSE 2.250; both undominated on tiny fixtures.

## Verification

Integrated snapshot: 356 tests run; 355 passed, 1 optional OpenCV test skipped, zero failures (59.901 seconds). Four additional test methods plus expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Expose profile ranking via bounded offline CLI and export atomic ranking reports with benchmark source digest.

