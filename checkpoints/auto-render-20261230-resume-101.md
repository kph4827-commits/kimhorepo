# render checkpoint 101 — 2026-12-30 KST

Base: 103fcb76a1a25be53dc4588d7c97b7f67ad654efa71134bd07a0b1f6389d56af
Branch: auto/render-20261227-1628
Manual start 10:15:12 KST. Existing hourly schedule unchanged. Compared main (behind 0), own HEAD, prior checkpoint and related open issues.

Changes: video_engine/glb_preview.py, tests/test_glb_preview.py.
Actual CPU Blender and FFmpeg: one original triangular skinned mesh, one armature, 3 distinct evaluated poses at 24 fps, 64x64 H.264, fixed camera. Existing PNG and turntable tests passed. Single GLB import, no per-frame reimport. No general render speed or production quality claim.

Executed targeted regression: `PYTHONPATH=.:tests python -m unittest -v test_glb_preview.GLBPreviewTests.test_actual_animated_rig_fixed_camera test_glb_preview.GLBPreviewTests.test_preflight_rejects_bad_identity_and_external ; PYTHONPATH=.:tests python -m unittest -v test_glb_preview.GLBPreviewTests.test_actual_cpu_import_preview test_glb_preview.GLBPreviewTests.test_actual_turntable_h264_import_once` (exit 0; passed 4, failed 0, skipped 0; 3.419 + 4.657s unittest time). `python -m compileall -q sixthfive` exit 0. Shared cross-module smoke: contact→story, reference→adapter/cache passed (2 checks). Full branch suite, production rendering, PC/mobile local worktrees not verified. Temporary test outputs removed; no paid APIs or model downloads.

Next: Frame animated bounds across motion, support explicit animation selection and job offsets; test rig adapter.
