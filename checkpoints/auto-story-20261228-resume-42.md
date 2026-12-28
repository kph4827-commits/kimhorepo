# Auto development run 42 — story

Base: 7d0aee521a0f6e826e34ff68913777bc122b117325a7c7781007d8ca8269d83e

Reuse authored dialogue intervals from compilation instead of validating twice, use cast set for speaker lookup. Four-scene test reduces dialogue timing calls 8 -> 4; public compile_story result unchanged.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_single_timing_validation test_story_scene_contract test_story_frame_contract` — 5 passed, 0 failed/skipped, 0.001 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 8.897 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps, 4 -> 2 renders, exact decoded comparison, block luma SSIM 1.0, 8-frame repeated clip assembly. No music/audio.

Allocation peaks are tracemalloc, not total RSS. No complete regression, main merge, GPU/4K or PC/mobile synchronization performed. Next: profile downstream rendering and longer multi-scene assembly using current branch heads.
