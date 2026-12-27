# story checkpoint — 2026-12-27 — continuation 12

Previous verified branch head: 37aa59386be08ff2675824c103e6892e70085660035025e5df2ea2b0ac91021c

## Implementation

cue voice RMS gain normalization with peak cap

Optional two-pass bounded PCM16 per-cue sample RMS normalization, max boost and sample peak cap, preserve silence and cue length. Actual two synthetic PCM clips, target -20dBFS: gains 3.2767 and 0.5461, 6400 voice samples/16000 total; 12 frame MP4 4765B. Not LUFS, perceptual matching or voice recognition; speech quality and tail alignment pending.

## Verification

Integrated snapshot: 230 tests, 229 passed, 1 optional OpenCV skipped, 0 failures (9.018 s). 10 new tests. Actual test media removed. No paid API.

## Next

Measure output cue boundaries and add speech-friendly fades or loudness diagnostics.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

