# render resume 127 — 2026-12-30 KST

Parent: 0e4cb79f99471643ba2646034dbeb8aa9a6bf1c70f7d73d647931ff7dc3100fc

## Actual implementation and tests
Allow explicit max_preview_frames up to 96, with both raw RGB and pixel-sample budgets required beyond 24 frames. Keep default 24, absolute pixel-sample/timeout limits and existing shared scale job planner. Real CPU Blender 25-frame 64x64 H.264 24fps turntable passed, one import and one geometry bounds scan; previous 24-frame per-job cap would require at least two jobs. Actual 2-frame regression also passed. No high-resolution long-shot benchmark.

- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.LongPreviewTests test_glb_preview.GLBPreviewTests.test_actual_turntable_h264_import_once test_glb_preview.GLBPreviewTests.test_global_orbit_step_limit_checks_midpoint_even_in_edge_chunk`: exit 0; 4 passed, 0 failed, 0 skipped; 7.276 s.
- `python -m compileall -q video_engine/glb_preview.py`: source syntax verified in combined command, exit 0.
- Targeted tests, not whole repository; no physical Android/PC, production-quality 4K/60fps or full AI training validation. Temporary media removed. No paid API.

## Next
Extend shared-scale planner only after explicit long-job policy integration and test multi-job continuity.

Dedicated branch only; no main merge.
