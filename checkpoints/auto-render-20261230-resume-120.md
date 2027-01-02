# Kimho AI — render checkpoint 120

Date: 2026-12-30 (KST)
Branch: auto/render-20261227-1628
Parent: d4fe9949db99e669f7fe92e6d0a8394b77e7e8181339891f5778006c8ea6fe64

## Implemented
Optional orbit_frame_offset/orbit_total_frames use the same global linear angle list for actual Blender rendering and shared-scale planning. Whole vs split plan scale matches, validates boundary offsets, reports angles. Compatible default local orbit.

## Verification
- Python compileall passed.
- 4 regression tests passed, no skips, 18.412s. Across five module checkouts: 109 passed.
- Command: `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_split_glb_orbit_matches_whole_shot_and_actual_render test_glb_preview.GLBPreviewTests.test_shared_shot_scale_preflights_different_job_targets test_glb_preview.GLBPreviewTests.test_adaptive_camera_scale_fits_margin_and_supports_fixed_reuse test_glb_preview.GLBPreviewTests.test_camera_coverage_margin_preflight` (local module checkout, not entire repository).
- Integrated final Blender/FFmpeg original GLB fixture: 1920x1080, 24fps, H.264 / silent AAC, three 4-frame jobs, 12 frames. Global angles 0..12 degrees, uniform 12/11 degree steps across boundaries. Shared exact scale 15.703375816345215, minimum camera margin 0.12003801893021854 >= .12; 24 analytical planning axes; 96 actual corner checks; 24 motion pose rows checked; 27 visible particle rows verified. One asset generation and cache hit, one shared skin payload check. Actual scene seam and A/V timing passed (0ms offset), one decoded video pass. Deliberately authored impossible hold on moving window [4,8) caused exactly one expected excess_motion failure; repair planner selected the one original 4-frame job and left 8 frames unselected (2 of 3 jobs). This demonstrates selection only, not repaired delivery or measured end-to-end time savings. Final test runtime 26.047s. Temporary test media deleted.
- Full repository suite, actual repair rerender/reassembly, long-form, mobile deployment, model training and overall performance speedup not verified. No paid APIs; no main merge.

## Next
Test longer curved/variable speed orbits and quality on production assets.
