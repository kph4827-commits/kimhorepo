# Bound processed RGB quality workload

Base: e59c303feac15a94a62a7d0ca88092ec05fb71a8d37ad172eef1545f3f682b91

Add optional max_decoded_rgb_bytes to full-video inspect_mp4, reject budgets smaller than two frames before decoding, limit processed RGB payload before metrics and report processed_rgb_bytes. Decoder may yield one extra frame to detect overflow; not a peak RAM or total decoded-bytes guarantee. Keep existing seam and default inspection behavior.

Changed: video_engine/decoded_quality.py, tests/test_inspect_rgb_budget.py.

Targeted tests in isolated fetched-source directory work3: `PYTHONPATH=.:tests python -m unittest -v test_fused_inspection test_inspect_rgb_budget test_seam_rgb_budget test_sparse_seam_conversion` — 6 passed, 0 failed, 0 skipped, exit 0, 1.400s. The other branch modules and tests were not copied wholesale; full repository regression not run. Real FFmpeg H.264 encode/decode was included; unrelated camera/encoder test module not run. 

Five-branch combined smoke: original robot 4-frame story at 24 FPS, packed mirrored arm motion, 64x64 CPU Blender (1 sample), H.264 FFmpeg cache artifact, decoded RGB inspection, same job repeated (cache hit). Result: 4 rendered frames, 591 input JSON bytes, 49152 processed RGB bytes, 16384 peak planned pixel-samples, one renderer invocation across two requests, 5.513s wall time. Temp media removed. Tested in integration2 with the changed branch source files and read-only dependencies, using build_frame_scene_contract, scene_render_jobs, summarize_scene_render_budget, pack_motion_contract, mirror_arm_motion, materialize_scene_jobs, render_blender_motion_smoke and inspect_mp4. No 1080p/4K, commercial-quality, GPU or full performance comparison claim. Main unchanged. No paid API.

Next: expand regression if shared contracts change; test production resolutions on capable full checkout. Preserve branch boundaries.
