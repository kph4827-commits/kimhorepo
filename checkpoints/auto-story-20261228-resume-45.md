# Auto development run 45 — story

Base: 9232e9f09c8f7058ac085b13dce580da87ea8800befe341292eceb2f3d0e2f65

Add explicit total job budget max_jobs (default preserves existing cap); reject oversized scene before generating that scene's jobs. Replace copied dialogue adjacency list with itertools.pairwise. Test 6-job budget succeeds, 5 rejects; no speed claim.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_scene_job_budget test_scene_render_jobs test_dialogue_sweep` — 3 passed, 0 failed/skipped, 0.003 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 12.447 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps; 553 -> 465 input bytes, 4 -> 2 renders/decodes, 3 -> 1 PNG pair differences, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame combined clip and 4-frame stream copy, 2 probes. No audio.

Timing is local sample concurrent with integration, not production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer sequence profiling with explicit resource budget, preserve actual quality.
