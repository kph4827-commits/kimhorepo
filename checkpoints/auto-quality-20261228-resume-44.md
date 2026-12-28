# Auto development run 44 — quality

Base: bfff5a759ce3dc1b66d6687964b66076f6e9878d2206520947b63ed427547ec6

Precompute normalized region slices on first difference frame; snapshot region bounds. 2 regions x 9 pairs: floor/ceil calls 72 -> 8; output equivalence tests pass.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_region_slice_cache test_multi_region_motion test_fused_inspection` — 4 passed, 0 failed/skipped, 0.004 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 10.710 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps, 4 -> 2 renders/decodes, 3 -> 1 PNG pair differences, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame combined clip and 4-frame copy without reencode, exact copy pixels. Silent video.

Timing is local sample, not production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer 3D sequence profiling, verify optional stream-copy on additional approved fixtures.
