# Auto development run 44 — story

Base: b7e2658eb7a7a6096cfb2dea2de8b4910d6181ff3e22a5167c75cb23e5bf0281

Share field-copy helper; skip deepcopy for exact immutable JSON scalar types; mutable values still isolated. 10000 realistic jobs, exact packed/unpacked parity, seven alternating runs pack median 0.127551 -> 0.090525 s; unpack 0.111844 -> 0.110912 s (small, not conclusive).

Tests: `PYTHONPATH=tests:. python -m unittest -v test_scalar_job_copy test_indexed_metadata_reuse test_packed_scene_plan test_one_pass_index` — 4 passed, 0 failed/skipped, 0.009 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 10.710 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps, 4 -> 2 renders/decodes, 3 -> 1 PNG pair differences, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame combined clip and 4-frame copy without reencode, exact copy pixels. Silent video.

Timing is local sample, not production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer 3D sequence profiling, verify optional stream-copy on additional approved fixtures.
