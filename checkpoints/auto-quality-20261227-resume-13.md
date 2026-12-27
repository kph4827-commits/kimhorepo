# quality checkpoint — 2026-12-27 — continuation 13

Previous verified branch head: fca9b3390d387ff99658d81e37923cbfe0020f4a1b29e3a9938166008b631271

## Implementation

localize timed quality errors to named shots

Ordered nonoverlapping relative reference windows report per-shot pixel/timing error, frame count, maxima, mean and unassigned frames. Empty shot pass state is unknown, not a pass. Actual MP4 24 frames: first 12 passed; second 12 correctly flagged exactly one deliberately corrupted reference frame.

## Verification

Integrated snapshot: 241 tests run; 240 passed, 1 optional OpenCV test skipped. Eleven new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Next

Add per-shot structural quality/AV sync metrics and machine-readable severity summaries.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

