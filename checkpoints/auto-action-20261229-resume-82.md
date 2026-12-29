# Reuse packed validation for motion transforms

Base: 41b99ec2bc54db4ca8ded0c5331fe9a465a70f4e1f9524862ae480fd2e1197f8

Mirror, reverse and ping-pong reuse packed direct-coordinate validation before copying, avoiding 3 temporary coordinate slices per pose (3→0). Preserve original arrays, exact transform and invalid-coordinate detection.

Changed: video_engine/arm_ik3d.py, tests/test_packed_mirror.py.

Targeted tests in isolated fetched-source directory work2: `python -m unittest discover -s tests -v` — 9 passed, 0 failed, 0 skipped, exit 0, 0.010s. The other branch modules and tests were not copied wholesale; full repository regression not run. 

Five-branch combined smoke: original robot 4-frame story at 24 FPS, packed mirrored arm motion, 64x64 CPU Blender (1 sample), H.264 FFmpeg cache artifact, decoded RGB inspection, same job repeated (cache hit). Result: 4 rendered frames, 591 input JSON bytes, 49152 processed RGB bytes, 16384 peak planned pixel-samples, one renderer invocation across two requests, 5.513s wall time. Temp media removed. Tested in integration2 with the changed branch source files and read-only dependencies, using build_frame_scene_contract, scene_render_jobs, summarize_scene_render_budget, pack_motion_contract, mirror_arm_motion, materialize_scene_jobs, render_blender_motion_smoke and inspect_mp4. No 1080p/4K, commercial-quality, GPU or full performance comparison claim. Main unchanged. No paid API.

Next: expand regression if shared contracts change; test production resolutions on capable full checkout. Preserve branch boundaries.
