# Kimho AI — render checkpoint 121

Date: 2026-12-30 (KST)
Branch: auto/render-20261227-1628
Parent: dd869a34c02683751a59d23d258ead0b27ea9ed93e9139ecee63cfd8649b8a18

## Implemented
Optional smooth orbit uses the same eased global timeline in planner and renderer. Exposes evaluated mesh world-space AABB from existing pose scan, with null when scan is skipped. Static geometry still scans once; animated jobs scan existing frames only.

## Verification
- Python compileall passed.
- 4 regression tests passed, no skips, 22.095s. Across five local module checkouts: 115 tests passed.
- Command: `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_smooth_orbit_reports_evaluated_bounds_without_extra_pose_scan test_glb_preview.GLBPreviewTests.test_split_glb_orbit_matches_whole_shot_and_actual_render test_glb_preview.GLBPreviewTests.test_shared_shot_scale_preflights_different_job_targets test_glb_preview.GLBPreviewTests.test_adaptive_camera_scale_fits_margin_and_supports_fixed_reuse` (module checkout; not entire repository).
- Actual end-to-end original GLB fixture: 1920x1080, 24fps, H.264 / supplied silence AAC; 3 jobs, 12 frames. Smooth 0..12 degree orbit, one shared scale, actual min margin 0.12003801893021854 >= .12. Actual evaluated mesh bounds plus 24 pose rows, verified skin payload and 27 visible spark rows. Injected a genuinely frozen middle clip: initial gate reported insufficient_motion and static_run on [4,8), rejected and did not publish. Selected exactly one job; actually rerendered 4 frames, reused 8 frames from 2 fingerprint-matched snapshots; original clip fingerprints remained unchanged. Reassembled video by stream copy (no video reencode), final gate passed, published candidate, A/V end offset 0 ms. One full decoded pass per gate (initial + final), total integration runtime 38.965s including initial fixture, injection and actual retry. Test media temporary, deleted. 66.7% fewer rerender frames than all three jobs, not a measured overall runtime speedup.
- Earlier run caught a 1-frame faulty test fixture instead of intended 4-frame freeze; corrected fixture by looping extracted still at 24fps, reran successfully. First render test expected duplicate scans of static geometry; corrected test expectation to one scan, reran all four successfully.
- No paid APIs or main merge. Full repo suite, longer production video, Windows/Android publication behavior (local Linux symlinks and hardlinks), multi-attempt automatic correction and deployment not verified. Callbacks trusted; snapshots must remain immutable during assembly.

## Next
Use actual production character assets and benchmark longer scene profiles.
