# quality checkpoint — 2026-12-27 — continuation 8

Previous verified branch head: 38bb3b29bbdab58cc66c6e9bd8a169e40b8f3131fa70f5b8477c43bf74479137

## Implementation

decoded frame timestamp and cadence gate

Stream ffprobe presentation timestamps, reject missing/nonincreasing/irregular timing, report drift and count mismatch. Integrate opt-in expected_fps in inspect_mp4. Real 24-frame CFR video: zero bad gaps and zero bad drift frames; max gap error 0.000667 ms and max cumulative drift 0.000333 ms (ffprobe timestamp precision). Audio synchronization not measured.

## Verification

Integrated snapshot: 181 tests, 180 passed, 1 optional OpenCV skipped, 0 failures (5.174 s). Temporary test outputs removed. No paid API.

## Next

Add audio/video duration alignment and VFR-aware policy.

Separate branch, no main/mobile merge, non-forced ref updates with expected parent.

