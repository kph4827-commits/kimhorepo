# render checkpoint — 2026-12-31 KST

- Base: 60b52175d213860acbb699c73a9027cf1750473f770c024cf4fb04ace064e2b7
- Changes: video_engine/glb_preview.py, tests/test_glb_preview.py; Add bounded neutral ground plane to GLB character previews.
- Test: `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.StaticFrameReuseTests.test_ground_stage_preserves_imported_geometry_and_framing test_glb_preview.GLBPreviewTests.test_camera_view_preflight test_glb_preview.GLBPreviewTests.test_camera_coverage_margin_preflight test_glb_preview.LongCameraPlannerTests.test_long_fixed_state_reuses_projections_and_cap`
- Exit 0; 4 passed, 0 failed, 0 skipped; 8.466s; compileall exit 0.
- CPU Blender 2 actual 64x64 previews (stage off/on); character bounds, imported mesh count, vertices, framing and hash identical. Ground effect achieved with one stage object; no GPU/quality benchmark. Explicit world-Z, not automatic physical collision.
- Next: Cross-branch rigged scene integration and higher resolution representative delivery. Full unrelated suite/GPU and PC/mobile working tree not checked. No paid backend.
