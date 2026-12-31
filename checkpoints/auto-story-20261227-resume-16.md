# story checkpoint — 2026-12-27 — continuation 16

Previous verified branch head: 4574867a242ef5aae1f164dac1187bc5d37499cdea56d4e375326968525717ca

## Implementation

add cue gain caps and normalized sample manifests

Cue-indexed normalization cap can only lower global gain limit; returned immutable cue manifests include sample interval, applied gain, effective cap and fade sample counts; forward through resampling and movie export. Actual synthetic 16kHz 2 cues, gains 1.0 and 1.99526 (caps 0 and 6dB), cue2 80/320 attack/release samples, 12-frame H264/AAC. No actual speech/perceptual quality validation.

## Verification

Integrated snapshot: 278 tests run; 277 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Export a sanitized machine-readable cue manifest and add per-cue target RMS opt-in with actual supplied speech if available.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

