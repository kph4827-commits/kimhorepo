# Auto development run 45 — recovery

Base: 7900fec08f2f36cd97380ee4b1bb6d4928f58f3b7628b27b5788b15420c02a2d

Fuse output stream format and per-frame cadence into one ffprobe invocation for single-clip remux. Total probes 3 -> 2, actual copy exact pixels and cadence, malformed cadence rejected.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_fused_copy_probe test_single_clip_copy_policy test_clip_assembly` — 3 passed, 0 failed/skipped, 1.381 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 12.447 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps; 553 -> 465 input bytes, 4 -> 2 renders/decodes, 3 -> 1 PNG pair differences, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame combined clip and 4-frame stream copy, 2 probes. No audio.

Timing is local sample concurrent with integration, not production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer sequence profiling with explicit resource budget, preserve actual quality.
