# render checkpoint — 2026-12-27 — continuation 10

Previous verified branch head: 715499ee862cebcdda116d4a91141dffe16ed0ccbd0e48d5df106a04d45b4b4d

## Implementation

measure decoded RGB quality alongside encoding speed

Optional decoded RGB MAE/MSE/PSNR and worst-frame error; replay hash and frame count verified, quality decode outside timing. Real procedural 320x180 24-frame test: CRF18 4269 bytes, PSNR 37.1085 dB, MAE 1.8844; CRF28 3432 bytes, PSNR 34.0899 dB, MAE 2.9981. Pixel error includes RGB/YUV conversion and is not perceptual quality.

## Verification

Integrated working snapshot: 209 tests, 208 passed, 1 optional OpenCV skipped, 0 failures (6.856 s). 14 new tests. Actual test media removed. No paid API.

## Next

Extend to repeated quality reports and GPU/device benchmarking.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

