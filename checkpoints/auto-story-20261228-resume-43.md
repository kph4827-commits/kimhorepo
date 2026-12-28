# Auto development run 43 — story

Base: 62ad16d4ee70f9f380f7a0639b9cac1c787fa914b632b00f359beae81f216944

Validate indexed scene metadata once for each referenced scene; fast-copy immutable string metadata/list while preserving deep-copy fallback. 10000 jobs/10 scenes: 10000 -> 10 validations, exact expanded output, peak 2804560 -> 2648128 bytes; median 7 alternating runs 0.050777 -> 0.018607 s.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_indexed_metadata_reuse test_direct_plan_expansion test_indexed_scene_plan test_one_pass_index` — 4 passed, 0 failed/skipped, 0.003 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 9.296 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps; 4 -> 2 renders and PNG decodes, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame repeated clip assembly. No audio. Story fast-copy refinement independently retested after integration.

Allocation peaks are tracemalloc, not total RSS; timing sample is not a production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer scene sequences and targeted profiling on latest branch heads.
