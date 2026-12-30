# Kimho AI render checkpoint 109

Parent: df1a86f35133f55992e968a5d6fe3f42cc8c897185fbe34d8c3d12f718e544a4
Date: 2026-12-30 KST

## Change
Add shared clay material inspection mode

Optional material_mode=clay replaces imported mesh slots with one neutral rough shader; original source digest and bounds unchanged; later sparks keep emission. Original is default. No runtime speedup claimed.

## Executed verification
- `python -m compileall -q video_engine tests`: exit 0.
- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_material_mode_preflight test_glb_preview.GLBPreviewTests.test_clay_preview_preserves_source_and_framing test_glb_preview.GLBPreviewTests.test_actual_emissive_particle_window_reuses_pool test_glb_preview.GLBPreviewTests.test_preflight_rejects_bad_identity_and_external test_glb_preview.GLBPreviewTests.test_fixed_camera_bounds_reuse_exact_framing`: selected branch tests only, exit 0.

```
----------------------------------------------------------------------
Ran 5 tests in 13.277s

OK
```

Cross-branch local integration: original synthetic GLB with one morph animation, two adjacent 2-frame 1920x1080 CPU Blender renders, H.264 concat, 24fps. Temporary assets/videos removed on exit. Fused seam gate used max change .1, radius 1, max context ratio 10, dark fraction allowed 1 and flicker candidates 4. Not a full production animation/artistic quality or training test.

```json
{"resolution": [1920, 1080], "fps": 24, "frames": 4, "codec": "h264", "jobs": 2, "animation_offsets": [0, 2], "bound_scans": 0, "cache_generations": 1, "cache_hit": true, "payload_bytes_before": 240, "payload_bytes_after": 156, "seam_decode_calls": 1, "seams": {"passed": true, "measurements": [{"frame": 2, "change": 0.002744241961187767, "passed": true, "context_pairs": 2, "context_mean_change": 0.0027559707975268297, "context_ratio": 0.9957442087740597, "context_passed": true}], "limit": 0.1}, "material_mode": "clay", "lighting_preset": "dramatic", "encoded_bytes": 31360, "seconds": 10.988}
```

No paid API. Main unchanged; private PC/mobile worktree, other branch files/tests and full quality not verified. Next: material-aware camera/lighting checks; actual full-quality shading not proven.
