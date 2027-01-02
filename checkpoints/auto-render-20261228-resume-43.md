# Auto development run 43 — render

Base: f510550c5ee09c44bf38a95a951e3e90616e2b320c75d079dae25a94861fa8fb

Two-entry inode/stat keyed decoded PNG LRU. Real A-B-A-B clip: 4 -> 2 PNG decodes, exact pixel/luminance parity; copied files still validated.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_png_repeat_cache test_png_validation_reuse test_repeat_render_policy` — 3 passed, 0 failed/skipped, 0.055 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 9.296 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps; 4 -> 2 renders and PNG decodes, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame repeated clip assembly. No audio. Story fast-copy refinement independently retested after integration.

Allocation peaks are tracemalloc, not total RSS; timing sample is not a production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer scene sequences and targeted profiling on latest branch heads.
