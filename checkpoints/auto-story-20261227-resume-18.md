# story checkpoint — 2026-12-27 — continuation 18

Previous verified branch head: 32404ebec0ef7a6e1fdbd9defc1c3d88eb6fdc5ed332f25a6d284bbb8f8f5cf3

## Implementation

measure post-fade PCM levels and return movie cue manifest

Optional streaming post-fade PCM16 RMS/peak relative to 32768 per cue; silence null with measurement flag; story movie result exposes immutable voice-track manifest. Actual synthetic 16kHz 2 cues, -20/-40 targets: first measured RMS -20.624dBFS, peak -19.999dBFS after fade; second -39.992dBFS RMS and peak; real 12-frame H264/AAC. Values pre-AAC, not integrated loudness or proof of speech quality.

## Verification

Integrated snapshot: 302 tests run; 301 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Add post-encode AAC level verification and compare against pre-mux levels with explicit codec tolerances.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

