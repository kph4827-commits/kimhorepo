# story checkpoint — 2026-12-27 — continuation 7

Previous verified branch head: 9d4be1fea26a596cd5da1070c6b12c4f9142eff0f8cb92d22bda27e87f266770

## Implementation

route-aware Korean UTF8 dialogue subtitles

Preserve selected scene dialogue when compiling and export non-overlapping timed SRT with weighted reading estimates. Real two Korean captions, 107 bytes, 1.500–2.750 s and 2.750–4.000 s. Deterministic estimates, not audio alignment.

## Validation

Integrated snapshot: 167 tests, 166 passed, 1 optional OpenCV skipped, 0 failures (4.737 s). Temporary files removed. No paid API.

## Next

Add measured dialogue cue timing and subtitle rendering integration.

Separate working branch; no main/mobile merge; branch-head lease required.

