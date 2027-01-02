# Auto development run 45 — render

Base: 4f1e470d2f25336aeb60e82d19d65df7bf6347b906e349548dc0497df4078f40

Serialize only Blender-consumed pose fields using compact streamed JSON; preserve full per-pose metadata and secondary poses. Actual 4-frame input 553 -> 465 bytes, exact rendered pixels.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_motion_input_compact test_png_pair_cache test_repeat_render_policy` — 3 passed, 0 failed/skipped, 0.066 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 12.447 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps; 553 -> 465 input bytes, 4 -> 2 renders/decodes, 3 -> 1 PNG pair differences, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame combined clip and 4-frame stream copy, 2 probes. No audio.

Timing is local sample concurrent with integration, not production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer sequence profiling with explicit resource budget, preserve actual quality.
