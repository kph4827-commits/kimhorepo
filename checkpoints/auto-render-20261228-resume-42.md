# Auto development run 42 — render

Base: d03eba499a0c280a893820986b5735b966c5da4c8286896479a31f45f3d63545

Opt-in nonconsecutive repeated pose reuse, keyed by both arm geometries; default behavior retained. Actual A-B-A-B sample renders 4 -> 2, pixel-exact decoded output, SSIM 1.0.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_repeat_render_policy test_render_hold_options test_png_validation_reuse` — 4 passed, 0 failed/skipped, 0.056 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 8.897 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps, 4 -> 2 renders, exact decoded comparison, block luma SSIM 1.0, 8-frame repeated clip assembly. No music/audio.

Allocation peaks are tracemalloc, not total RSS. No complete regression, main merge, GPU/4K or PC/mobile synchronization performed. Next: profile downstream rendering and longer multi-scene assembly using current branch heads.
