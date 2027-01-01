# quality checkpoint — 2026-12-27 — continuation 11

Previous verified branch head: a6d5669d869dd971ee224d7d387a2fef2058015ba7bb2d9e8f036a30d183b6d0

## Implementation

compare decoded timestamps against reference timeline

Streaming per-index reference/decoded PTS alignment with relative/absolute mode; catches count, monotonicity and drift errors. Actual 24-frame CFR sample matched 24/24, zero bad frames, max timing error 0.000333ms due ffprobe resolution. Does not compare image content or audio cues.

## Verification

Integrated snapshot: 220 tests, 219 passed, 1 optional OpenCV skipped, 0 failures (7.908 s). 11 new tests. Actual test media removed. No paid API.

## Next

Combine frame content and PTS correspondence, audio cue alignment.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

