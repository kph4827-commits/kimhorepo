# Gate peak per-job story workload

Base: 82f54cff1c32eb625464156dd11eae975dbf2e10f535aad1a2baccf8a4fcca7e

Add optional independent peak per-job RGB and pixel-sample limits to summary. Compute from existing split arithmetic; preserve default field set and do not materialize jobs. Boundaries 49152 RGB bytes and 32768 pixel-samples for four 64x64 frames at two samples were verified.

Changed: video_engine/story_scene_contract.py, tests/test_scene_sample_budget.py.

Targeted tests in isolated fetched-source directory work5: `python -m unittest discover -s tests -v` — 5 passed, 0 failed, 0 skipped, exit 0, 0.002s. The other branch modules and tests were not copied wholesale; full repository regression not run. 

Five-branch combined smoke: original robot 4-frame story at 24 FPS, packed mirrored arm motion, 64x64 CPU Blender (1 sample), H.264 FFmpeg cache artifact, decoded RGB inspection, same job repeated (cache hit). Result: 4 rendered frames, 591 input JSON bytes, 49152 processed RGB bytes, 16384 peak planned pixel-samples, one renderer invocation across two requests, 5.513s wall time. Temp media removed. Tested in integration2 with the changed branch source files and read-only dependencies, using build_frame_scene_contract, scene_render_jobs, summarize_scene_render_budget, pack_motion_contract, mirror_arm_motion, materialize_scene_jobs, render_blender_motion_smoke and inspect_mp4. No 1080p/4K, commercial-quality, GPU or full performance comparison claim. Main unchanged. No paid API.

Next: expand regression if shared contracts change; test production resolutions on capable full checkout. Preserve branch boundaries.
