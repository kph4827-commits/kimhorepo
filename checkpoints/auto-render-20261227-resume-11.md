# render checkpoint — 2026-12-27 — continuation 11

Previous verified branch head: e8d32240bda9c71ac8ce2736d30565028b5557703c62d377228ebb7c4ddcb919

## Implementation

aggregate repeated decoded quality measurements

Optional repeated quality runs compute median MAE/MSE, PSNR from median MSE and maximum worst-frame MAE, with prior rotated order and input hash checks. Actual 24-frame 320x180 sample, 3 runs/profile: CRF18 median 0.1039s, 4269B, 37.1085dB; CRF28 0.1181s, 3432B, 34.0899dB. One host/scene; not perceptual quality or GPU benchmark.

## Verification

Integrated snapshot: 220 tests, 219 passed, 1 optional OpenCV skipped, 0 failures (7.908 s). 11 new tests. Actual test media removed. No paid API.

## Next

Generate multi-scene profile reports, GPU/device measurement.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

