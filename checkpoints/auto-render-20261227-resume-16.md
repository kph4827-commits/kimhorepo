# render checkpoint — 2026-12-27 — continuation 16

Previous verified branch head: bc58f17f4dd105e10a1bbe1b5943835a93ec5798b1895a66429691912d6fae68

## Implementation

record CPU affinity and benchmark timing noise floor

Report stable CPU affinity metadata and separate diagnostic report-write host load, retain exact environment match; optional absolute timing noise floor does not suppress size/MSE regressions. Actual 4 CPU encodes: affinity 9 CPUs, current -8.70% time / -0.008935s, equal size/MSE, 0.1s noise floor, injected +1s regression detected. New environment metadata intentionally incompatible with old unannotated report identity; load sample is not during-encode measurement.

## Verification

Integrated snapshot: 278 tests run; 277 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Capture start/end load and repeated timing dispersion; add explicit legacy baseline migration policy.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

