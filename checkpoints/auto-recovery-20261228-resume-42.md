# Auto development run 42 — recovery

Base: 441d67f4adb7e175d2ac1d4fbb0debc287328eac006e99fd2c3ba3d93a63a00b

Forward optional repeated pose setting only on opt-in (default cache keys unchanged). Deduplicate repeated identical clip verification, reject conflicting evidence. Actual repeated clip assembly: input hashes 4 -> 2, input probes 2 -> 1, output probe retained; 8 output frames.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_repeated_clip_evidence test_clip_assembly test_repeat_cache_option test_cache_hash_budget` — 5 passed, 0 failed/skipped, 1.157 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 8.897 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps, 4 -> 2 renders, exact decoded comparison, block luma SSIM 1.0, 8-frame repeated clip assembly. No music/audio.

Allocation peaks are tracemalloc, not total RSS. No complete regression, main merge, GPU/4K or PC/mobile synchronization performed. Next: profile downstream rendering and longer multi-scene assembly using current branch heads.
