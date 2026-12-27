# render checkpoint — 2026-12-27 — continuation 9

Previous verified branch head: a262765bf726455ff0533a638bc01b55f2ff7905ec0086dbfd958afdddf63102

## Implementation

repeated CPU benchmark with rotated order

2–9 repeated runs with rotated CPU profile ordering, cross-run input digest checks and median/min/max wall time. Real 320x180 24-frame procedural graphics, 3 repetitions each: CRF18 median 0.0892 s/3887 B; CRF28 median 0.1119 s/3327 B; matching input SHA-256 prefix fe3849995b4b. One environment, not isolated encoder quality or GPU measurement.

## Verification

Restored exact source from repository (168 files plus verify script; no overlapping branch changes). Integrated snapshot: 195 tests, 194 passed, 1 optional OpenCV skipped, 0 failures (5.811 s). Temporary test media removed. No paid API.

## Next

Add representative decoded visual-quality comparison; physical GPU/mobile testing pending.

Separate work branch; no main/mobile merge; non-forced ref update with expected parent.

