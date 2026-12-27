# story checkpoint — 2026-12-27 — continuation 19

Previous verified branch head: 112079866c55583ab48a3cbe3db290fc44eb96c6dedcf895c76c3dd3c725e2a8

## Implementation

verify decoded AAC cue levels against PCM manifest

Decode actual first audio stream with local FFmpeg, compare cue-window RMS and peak, check coverage and silence tolerance; bounded decode and explicit per-cue mismatch. Synthetic 8kHz 2-cue AAC: RMS delta -0.01854dB, peak +0.04908dB, silent cue passed; decoded 7168 samples vs nominal 8000 with both cues covered. Not full-track coverage or A/V alignment verification.

## Verification

Integrated snapshot: 311 tests run; 310 passed, 1 optional OpenCV test skipped. Nine new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add decoded-stream duration and start-time policy independently from measured cue levels, including explicit truncation results.

