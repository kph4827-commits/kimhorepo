# Render resume 124 — 2026-12-30 KST

Parent: 5d33ba18c99c6a0d0bbcfcccc0d4633af0dc2f80ab404c198780bee2479556d8

## Implementation
Connect the process-visible CPU planner from 123 to the GLB preview Blender and FFmpeg commands. Cap worker threads at two as before, but use one on single-CPU hosts; expose the chosen count in the successful preview report. Avoid copying already-RGB decoded PNGs for uniformity checks. Non-RGB conversion and original pixel hashing are preserved.

## Actual verification
- `python -m compileall -q video_engine/glb_preview.py tests/test_glb_preview.py`: exit 0.
- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_single_cpu_turntable_avoids_rgb_copy test_glb_preview.GLBPreviewTests.test_preflight_rejects_bad_identity_and_external test_glb_preview.GLBPreviewTests.test_global_orbit_step_limit_checks_midpoint_even_in_edge_chunk test_glb_preview.GLBPreviewTests.test_camera_view_preflight`: 4 passed, 0 failed/skipped, 3.530 s, exit 0.
- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_actual_turntable_h264_import_once`: 1 passed, 0 failed/skipped, 4.530 s, exit 0.
- Actual Blender and FFmpeg pipeline, original tetrahedral GLB, 64x64, 2 frames, 24 fps, H.264: one-CPU simulated allocation uses Blender/encoder thread flags 1, 1 and 1, two distinct decoded RGB frames. Default allocation still produces valid output. Temporary videos removed by tests.
- Pillow synthetic 1920x1080 RGB image: extrema identical, conversion calls 1 -> 0; avoids a logical 6,220,800-byte RGB copy per frame (not measured process RSS). Best of three runs of 10 extrema checks: 0.07530 s -> 0.07401 s. Isolated microbenchmark, not total rendering speed.
- Only pinned GLB sources, direct dependencies, and selected tests were locally restored; full repository suite, long HD/4K/60fps, GPU, and physical PC/mobile not run. No paid APIs.

## Next
Bound GLB snapshot memory for near-limit asset sizes without invalidating fingerprint or self-contained resource guards; test long shot playback separately. Dedicated branch only; no main merge.
