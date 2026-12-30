# render resume 122 — 2026-12-30 KST

Parent: f8d0a0f79d6313778751566f9b0f1fdd6723d732c595b94a06e71708648469cc

## Implementation
Whole-shot peak angular-step guard and report for continuous split-job orbit; smooth easing discrete midpoint checked even for an edge job.

## Actual local tests
`PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_global_orbit_step_limit_checks_midpoint_even_in_edge_chunk test_glb_preview.GLBPreviewTests.test_smooth_orbit_reports_evaluated_bounds_without_extra_pose_scan test_glb_preview.GLBPreviewTests.test_split_glb_orbit_matches_whole_shot_and_actual_render test_glb_preview.GLBPreviewTests.test_adaptive_camera_scale_fits_margin_and_supports_fixed_reuse`

4 tests passed (16.777 s); no paid APIs.

## Cross-workstream smoke
Three 4-frame 1920x1080 H.264 jobs at 24 fps, 12 frames total. Initial frozen middle job rejected; first actual Blender rerender followed by intentional freeze fault also rejected; second actual Blender rerender passed. 8 replacement frames across 2 attempts; 2 unchanged jobs reused each time, 2 verified snapshots reused on second attempt. Pose rows 24 full vs 8 selected. Orbit peak 1.631856 degrees/frame (limit 2). Each assembly: 3 linked jobs, 0 copied bytes, one decode, video stream copy. Final A/V difference 0 ms. Runtime 48.57 s; temporary artifacts removed. Selected scene repair only; short fixture, not production quality or Android/Windows benchmark. Copy fallback tested with simulated link errors; final publication still needs a filesystem supporting hard links. Story nonzero scene offset separately tested after correcting absolute reason matching. Trusted callbacks must keep snapshots independent and immutable.

Dedicated branch only; no main merge. Continue from this checkpoint.
