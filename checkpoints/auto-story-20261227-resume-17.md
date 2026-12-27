# story checkpoint — 2026-12-27 — continuation 17

Previous verified branch head: 514b9183fee77003a5000c9ff9a02d057d0e36ed5d998d1536c85882d278d875

## Implementation

export sanitized voice manifests and cue RMS overrides

Optional cue-level sample RMS targets override global default and retain peak/gain caps; forwarded through resampling and movie export. Atomic sanitized numeric JSON cue manifest. Actual synthetic 16kHz two cues: targets -20/-40 dBFS, gains 3.2767/0.32767, 12-frame H264/AAC movie. Not LUFS or proof of speech quality; no real speech supplied.

## Verification

Integrated snapshot: 290 tests run; 289 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Return cue processing manifest with story movie result and optionally export post-fade measured sample RMS/peak diagnostics.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

