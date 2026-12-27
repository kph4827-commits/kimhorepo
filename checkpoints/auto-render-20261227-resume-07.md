# render checkpoint — 2026-12-27 — continuation 7

Previous verified branch head: 0f9e13d54b0a8d71f05691061b0efe26974322640c5dee8388a3b2acb7877ae6

## Implementation

configurable CPU H264 profile

Validated libx264 CRF/preset, project propagation and replay fallback. Real 320x180 12-frame random texture test: CRF18 506304 bytes, PSNR 12.9351 dB; CRF32 192639 bytes, PSNR 12.1986 dB. Random texture and chroma subsampling make these diagnostic, not typical quality results. Hardware not tested.

## Validation

Integrated snapshot: 167 tests, 166 passed, 1 optional OpenCV skipped, 0 failures (4.737 s). Temporary files removed. No paid API.

## Next

Benchmark representative scenes and mobile-device capability.

Separate working branch; no main/mobile merge; branch-head lease required.

