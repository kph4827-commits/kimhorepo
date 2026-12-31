# Auto development run 43 — recovery

Base: 3e6d739ff50a737e94d0901bdad668168e56ba7de26b231ced3ff7a9e0592acd

Fingerprint regular files using bounded reusable readinto buffer, retain all identity and limit checks. Exact SHA-256 for 6 MiB + 3 bytes, peak 2104204 -> 1055923 bytes. Existing cache verification remains enabled.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_fingerprint_buffer test_stage_artifact test_cache_hash_budget` — 5 passed, 0 failed/skipped, 0.025 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 9.296 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps; 4 -> 2 renders and PNG decodes, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame repeated clip assembly. No audio. Story fast-copy refinement independently retested after integration.

Allocation peaks are tracemalloc, not total RSS; timing sample is not a production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer scene sequences and targeted profiling on latest branch heads.
