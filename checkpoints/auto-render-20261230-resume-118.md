# Kimho AI — render checkpoint 118

Date: 2026-12-30 (KST)
Branch: auto/render-20261227-1628
Parent: a08f8cccd23f811b5fc6e4d99c00e7fca292bcd04791aec6e72406bd6448913f

## Implemented
Opt-in camera_fit_margin computes required orthographic scale from all eight bounds corners at every frame; reports horizontal/vertical margins and worst frame. camera_ortho_scale reuses the exact scale across jobs. Mutually exclusive, validated, single projection scan and no extra pose sampling. Existing fixed behavior preserved.

## Verification
- Python compileall passed.
- 5 selected regression tests passed, no skips, 26.181s. Across five modules: 103 tests passed.
- Command: `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_adaptive_camera_scale_fits_margin_and_supports_fixed_reuse test_glb_preview.GLBPreviewTests.test_actual_camera_coverage_accepts_safe_and_rejects_strict test_glb_preview.GLBPreviewTests.test_auto_particle_opacity_envelopes_preserve_far_faded_edge test_glb_preview.GLBPreviewTests.test_actual_animated_rig_fixed_camera test_glb_preview.GLBPreviewTests.test_camera_coverage_margin_preflight` (local module checkout).
- Integrated Blender/FFmpeg generated fixture: 1920x1080, 24fps, H.264 / silent AAC, two jobs, eight frames. Verified linked mesh IDs [0,3], one generation + cache hit, 18 particle rows, one shared shot box, exact shared camera scale 10.64130687713623 vs default 18.721088621351452, minimum coverage margin 0.12000378236398701, 64 corner checks across 8 frames. Both authored action windows passed (3 active pairs each); scene seam and A/V timing passed with one decoded-video pass. Runtime 20.673s. Test media temporary, not retained.
- Full repository suite, long-form production, mobile deployment, AI training, and general runtime speedup were not verified. No paid APIs; no merge to main.

## Next
Coordinate scene-wide fit across differing camera targets, then benchmark on longer sequences.
