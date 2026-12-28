# Auto development run 43 — action

Base: e51265edf6598efb5cc4cac1bc2c504b15b1a5ae01e008f4cf7b30463ebcca33

Share consecutive target solver between uniform and timed motion; 49-frame timed hold solves 49 -> 1, 25-frame moving shoulder hold solves 25 -> 1. Exact old/new timed contract parity.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_timed_target_reuse test_static_target_reuse test_timed_arm_motion test_moving_shoulder` — 6 passed, 0 failed/skipped, 0.003 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 9.296 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps; 4 -> 2 renders and PNG decodes, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame repeated clip assembly. No audio. Story fast-copy refinement independently retested after integration.

Allocation peaks are tracemalloc, not total RSS; timing sample is not a production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer scene sequences and targeted profiling on latest branch heads.
