# quality checkpoint — 2026-12-27 — continuation 7

Previous verified branch head: 98847a16d5dbd04e05cb716804b54ebecbfcbb25d2f68a0cb43086d34569cfb6

## Implementation

worst frame quality diagnostics

Track worst RGB MAE and block-luma SSIM with zero-based frame indices; optional per-frame gate. Synthetic 20-frame test flags isolated bad frame 8 even when average gate passes. Real CRF32 random texture: mean MAE 49.7081, worst 50.5894 at index 1, worst block SSIM 0.889232 at index 3. Not perceptual quality.

## Validation

Integrated snapshot: 167 tests, 166 passed, 1 optional OpenCV skipped, 0 failures (4.737 s). Temporary files removed. No paid API.

## Next

Add temporal alignment checks and representative test corpus.

Separate working branch; no main/mobile merge; branch-head lease required.

