# Cap motion JSON while writing

Base: a2d0d7a79c4a90aa3aa0d323382bd66502f12b143f85753c300b8ff31908b6ef

Optional private motion input byte cap now stops serialization before excess writes; JSON byte-identical at exact boundary. Synthetic payload was 48,167 bytes without cap; with cap 32, only 30 bytes written before rejection. No extra UTF-8 buffer; JSON is ASCII escaped. Rejected partial file stays only in private temporary directory and is removed by render caller.

Changed: video_engine/blender_smoke.py, tests/test_motion_input_compact.py.

Targeted tests in isolated fetched-source directory work1: `python -m unittest discover -s tests -v` — 6 passed, 0 failed, 0 skipped, exit 0, 0.027s. The other branch modules and tests were not copied wholesale; full repository regression not run. 

Five-branch combined smoke: original robot 4-frame story at 24 FPS, packed mirrored arm motion, 64x64 CPU Blender (1 sample), H.264 FFmpeg cache artifact, decoded RGB inspection, same job repeated (cache hit). Result: 4 rendered frames, 591 input JSON bytes, 49152 processed RGB bytes, 16384 peak planned pixel-samples, one renderer invocation across two requests, 5.513s wall time. Temp media removed. Tested in integration2 with the changed branch source files and read-only dependencies, using build_frame_scene_contract, scene_render_jobs, summarize_scene_render_budget, pack_motion_contract, mirror_arm_motion, materialize_scene_jobs, render_blender_motion_smoke and inspect_mp4. No 1080p/4K, commercial-quality, GPU or full performance comparison claim. Main unchanged. No paid API.

Next: expand regression if shared contracts change; test production resolutions on capable full checkout. Preserve branch boundaries.
