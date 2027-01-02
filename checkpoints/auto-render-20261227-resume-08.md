# render checkpoint — 2026-12-27 — continuation 8

Previous verified branch head: 2dc19c39d223add522b7b6862c3f385607a2b3ba30d45de22e7d8d012024a8c8

## Implementation

replay verified CPU profile benchmarks

Bounded, streaming repeatable encoding comparisons with identical SHA-256 input, wall time, output size and automatic test-media cleanup. Real 320x180 moving graphics, 24 frames: CRF18 4212 B in 0.1416 s, CRF28 3280 B in 0.1176 s; same SHA-256 prefix c6e0e256cb40. This is one run on one host, not a quality score.

## Verification

Integrated snapshot: 181 tests, 180 passed, 1 optional OpenCV skipped, 0 failures (5.174 s). Temporary test outputs removed. No paid API.

## Next

Repeat representative runs and add explicit quality comparison; actual GPU/device testing pending.

Separate branch, no main/mobile merge, non-forced ref updates with expected parent.

