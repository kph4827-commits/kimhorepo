# render resume 128 — 2026-12-30 KST

Parent: 6b0c34780362f80855fa23f3152cab3a3d8499047cbe5d8ae79e58e2d16ef0a8

## Implementation and verification
Explicit max_preview_frames up to 96 for shared-scale planning, with original aggregate 24576-frame cap. Consecutive equal view/angle/target states reuse exact projection calculation, preserving logical axis_projections and adding computed_axis_projections. 96-frame fixed camera: 192 logical projections, 2 computed (98.96% fewer). 25-frame orbit plan equals 12+13 split, actual 64x64 Blender 24fps output meets camera margin. Existing split and shared scale tests pass.

- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.LongCameraPlannerTests test_glb_preview.GLBPreviewTests.test_shared_shot_scale_preflights_different_job_targets test_glb_preview.GLBPreviewTests.test_split_glb_orbit_matches_whole_shot_and_actual_render`: exit 0; 4 passed, 0 failed, 0 skipped; 20.841 seconds.
- Combined source compileall: exit 0. Documentation correction followed by directly targeted test: 1 passed, 0.010s.
- Cross-workstream smoke (local temporary directory, namespace imports from five pinned/edited branch work copies): authored 25-frame storyboard and replayed cleared prop, generated 3 procedural 128x160 PNG character views (not trained AI, not the rendered mesh), 40 visible spark rows / pool 4, original triangular test GLB, CPU Blender 25 frames at 64x64, H.264 24fps, minimum camera margin 0.10003945309510281, FFmpeg cadence passed. Detected static spans [[0,1],[2,6],[7,18],[19,23]]; this is diagnostic, not a final visual quality pass. Actual runtime 4.165s; temporary media removed. No full HD/4K, device or production character animation test.
- Targeted regression only; no whole-repository suite or paid APIs.

## Next
Propagate long-job option through orchestrator job plan and evaluate long moving rigs at HD.

Dedicated branch only; no main merge.
