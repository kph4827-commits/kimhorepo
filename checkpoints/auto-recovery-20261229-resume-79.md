# Validate cache job FPS before expansion

Base: 8ac716670246760d94d1de72db09522ea3118313a6f87fe8485e540f97d6de92

Reject render jobs outside renderer-supported 24–60 FPS before cache or packed pose expansion; only packed batches allocate frame windows. Valid cached jobs still reuse renderer output. Unsupported 23/61 FPS requests rejected before unpack.

Changed: video_engine/render_job_cache.py, tests/test_render_batch_budget.py.

Targeted tests in isolated fetched-source directory work4: `python -m unittest discover -s tests -v` — 7 passed, 0 failed, 0 skipped, exit 0, 0.120s. The other branch modules and tests were not copied wholesale; full repository regression not run. 

Five-branch combined smoke: original robot 4-frame story at 24 FPS, packed mirrored arm motion, 64x64 CPU Blender (1 sample), H.264 FFmpeg cache artifact, decoded RGB inspection, same job repeated (cache hit). Result: 4 rendered frames, 591 input JSON bytes, 49152 processed RGB bytes, 16384 peak planned pixel-samples, one renderer invocation across two requests, 5.513s wall time. Temp media removed. Tested in integration2 with the changed branch source files and read-only dependencies, using build_frame_scene_contract, scene_render_jobs, summarize_scene_render_budget, pack_motion_contract, mirror_arm_motion, materialize_scene_jobs, render_blender_motion_smoke and inspect_mp4. No 1080p/4K, commercial-quality, GPU or full performance comparison claim. Main unchanged. No paid API.

Next: expand regression if shared contracts change; test production resolutions on capable full checkout. Preserve branch boundaries.
