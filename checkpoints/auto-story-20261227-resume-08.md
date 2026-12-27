# story checkpoint — 2026-12-27 — continuation 8

Previous verified branch head: e04fe0a29cb2f439c11f9af27e03c6b14b89e27961d07ccfb0171d48074c7d91

## Implementation

timed multilingual caption burn in

Pillow caption overlay with explicitly supplied local font, safe margins, deterministic line wrapping and active-cue cache; apply after scene transitions. Actual Korean Noto Sans CJK KR font, 320x180, 12 fps, two scene route: 24 frames, 6341 B MP4. Speech timing remains estimated and requires suitable font.

## Verification

Integrated snapshot: 181 tests, 180 passed, 1 optional OpenCV skipped, 0 failures (5.174 s). Temporary test outputs removed. No paid API.

## Next

Support author-provided exact dialogue timings and validate subtitle/audio alignment.

Separate branch, no main/mobile merge, non-forced ref updates with expected parent.

