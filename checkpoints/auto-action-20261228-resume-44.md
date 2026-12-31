# Auto development run 44 — action

Base: d14a7c1d20bd13ef9af6adbcaf6af80ab612edf0132d988006d11cde95422e7c

Optional release-distance hysteresis for bimanual contacts; default unchanged. Cache consecutive equal hand pairs: 6 -> 4 distances; authored oscillation test 4 -> 2 contact events with release threshold .2.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_contact_hysteresis test_bimanual_motion test_motion_holds` — 6 passed, 0 failed/skipped, 0.002 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 10.710 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps, 4 -> 2 renders/decodes, 3 -> 1 PNG pair differences, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame combined clip and 4-frame copy without reencode, exact copy pixels. Silent video.

Timing is local sample, not production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer 3D sequence profiling, verify optional stream-copy on additional approved fixtures.
