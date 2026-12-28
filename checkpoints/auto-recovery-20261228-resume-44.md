# Auto development run 44 — recovery

Base: 40d3303aa05fa54c524db140d8695dec2b0821f9b1a3504a6511bebc56c7d40c

Opt-in single verified H264 clip remux (no reencode), preserve default and validate actual PTS cadence, output format, input hash. Actual 4-frame result pixel-exact, rejects VFR cadence and multiple inputs when requested.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_single_clip_copy_policy test_clip_assembly test_repeated_clip_evidence` — 3 passed, 0 failed/skipped, 0.962 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 10.710 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps, 4 -> 2 renders/decodes, 3 -> 1 PNG pair differences, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame combined clip and 4-frame copy without reencode, exact copy pixels. Silent video.

Timing is local sample, not production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer 3D sequence profiling, verify optional stream-copy on additional approved fixtures.
