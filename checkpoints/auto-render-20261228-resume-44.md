# Auto development run 44 — render

Base: 057c8b36bda64260c314a84d71e926f385734ecb501a531f112966fc8e331e7a

Cache symmetric RGB difference for repeated inode/stat pairs; report PNG difference evaluations. Actual A-B-A-B: 3 -> 1 comparisons; 8-frame unit: 7 -> 1, exact values.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_png_pair_cache test_png_repeat_cache test_png_validation_reuse` — 3 passed, 0 failed/skipped, 0.014 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 10.710 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps, 4 -> 2 renders/decodes, 3 -> 1 PNG pair differences, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame combined clip and 4-frame copy without reencode, exact copy pixels. Silent video.

Timing is local sample, not production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer 3D sequence profiling, verify optional stream-copy on additional approved fixtures.
