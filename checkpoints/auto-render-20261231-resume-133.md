# render checkpoint — 2026-12-31 KST

- Base: b5f90060f5cd2b0d3557a32c6074ea7c5bc6e3c51437712101b6bd0d311de75a
- Changes: Share camera presets and render side and back turnaround views; video_engine/glb_preview.py, tests/test_glb_preview.py.
- Test: `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.StaticFrameReuseTests.test_actual_turnaround_views_share_scale_and_are_distinct test_glb_preview.StaticFrameReuseTests.test_denoise_setting_preflight test_glb_preview.GLBPreviewTests.test_preflight_rejects_bad_identity_and_external test_glb_preview.LongCameraPlannerTests.test_long_fixed_state_reuses_projections_and_cap`
- Exit 0; 4 passed, 0 failed, 0 skipped; unittest 11.494s. Syntax: compileall passed.
- Actual CPU Blender: 3 distinct decoded front/side/back PNG previews at 64x64, common framing scale and >=10% camera margin. One common direction map for render and planner, legacy views unchanged.
- Full unrelated suite/high resolution/GPU not run; PC/mobile uncommitted state unavailable; no paid backend.
- Next: Test authorized full character GLB via recovery adapter; high-resolution final character aesthetic not measured.
