# Kimho AI — render checkpoint 119

Date: 2026-12-30 (KST)
Branch: auto/render-20261227-1628
Parent: b0163311c110e970d82cf67d2319201ac5b744388e594efd04fe57ac01e39ecc

## Implemented
New plan_fixed_shot_camera_scale fits one scale before any job renders from fixed bounds, using AABB center/half-extent support projections on two camera axes per frame. Checks different view, orbit, offsets and tracks, leaves renderer corner validation enabled.

## Verification
- Python compileall passed.
- 4 regression tests passed, no skips, 19.441s. Across five local module checkouts: 106 tests passed.
- Command: `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_shared_shot_scale_preflights_different_job_targets test_glb_preview.GLBPreviewTests.test_adaptive_camera_scale_fits_margin_and_supports_fixed_reuse test_glb_preview.GLBPreviewTests.test_actual_camera_coverage_accepts_safe_and_rejects_strict test_glb_preview.GLBPreviewTests.test_camera_coverage_margin_preflight` (local module checkout, not entire repository).
- Integrated Blender/FFmpeg original generated GLB fixture: 1920x1080, 24fps, H.264 / silent AAC, two jobs, eight frames. One shared camera box and precomputed camera scale 16.08141326904297 for both jobs; job 2 requires wider framing than job 1 (10.641186487003903, 16.079805312659847). 16 analytical axis projections for planning; final actual camera verification of 64 corners retained, minimum measured margin 0.1200383513101036 >= .12. One asset generation and one cache hit; two verified linked mesh nodes, 18 verified visible particle rows. Weight checks reduced from 6 to 3 vertices on identical two-skin test input; joint count mismatch correctly rejected. Both authored window static-run policies passed; scene seam and A/V timing passed (-0.333 ms offset), one decoded video pass. Integration runtime 18.484s. Temporary test videos deleted.
- Full repository suite, long-form production, device deployment, AI training and overall speedup were not verified. No paid APIs, no main merge. Existing PR retained.

## Next
Test more varied wide/portrait orbit and longer shot profiles; actual rendering remains the final coverage check.
