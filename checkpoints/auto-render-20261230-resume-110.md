# Kimho AI render checkpoint 110

Parent: 8998d70b49aa67118571626a8acee461b94fb0686298f322c7d6652b3f2e34cc
Date: 2026-12-30 KST

## Change
Add stable front and high camera views

Optional camera_view selects three_quarter/front/high; one view vector reused for initial framing and orbit, bounds and original default preserved. Actual three 64x64 render views differ, same bounds.

## Executed verification
- `python -m compileall -q video_engine tests`: exit 0.
- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_camera_view_preflight test_glb_preview.GLBPreviewTests.test_fixed_camera_views_differ_and_preserve_bounds test_glb_preview.GLBPreviewTests.test_fixed_camera_bounds_reuse_exact_framing test_glb_preview.GLBPreviewTests.test_actual_emissive_particle_window_reuses_pool test_glb_preview.GLBPreviewTests.test_preflight_rejects_bad_identity_and_external`: selected branch tests only, exit 0.

```
----------------------------------------------------------------------
Ran 5 tests in 14.454s

OK
```

Cross-branch local integration: original tiny synthetic morph GLB; strict asset timing drives two adjacent 3-frame render jobs, 1920x1080 CPU Blender, H.264 concat at 24fps; front camera, clay diagnostic material, drag, scene-local particle windows. Temporary assets/videos removed on exit. Fused gate used max change .1, context radius 1, boundary ratio override 10, dark fraction allowed 1 and flicker candidates 6. Not a full production animation/artistic quality or model training test.

```json
{"resolution": [1920, 1080], "fps": 24, "frames": 6, "codec": "h264", "jobs": 2, "animation_offsets": [0, 3], "bound_scans": 0, "cache_generations": 1, "cache_hit": true, "animation_timing": {"schema_version": 1, "clips": [{"start_seconds": 0.0, "end_seconds": 0.25}], "unique_time_accessors": 1, "time_keys_checked": 2}, "camera_view": "front", "particle_counts": [[4, 4, 0], [4, 4, 0]], "seam_decode_calls": 1, "seams": {"passed": true, "measurements": [{"frame": 3, "change": 0.003264279734527556, "passed": true, "context_pairs": 2, "context_mean_change": 0.0023146420862583715, "context_ratio": 1.410274078185573, "context_limit": 10, "context_passed": true}], "limit": 0.1}, "material_mode": "clay", "lighting_preset": "dramatic", "encoded_bytes": 52597, "seconds": 11.801}
```

No paid API. No main edits; private PC/mobile worktree, other branch files/tests and full quality not verified. No measured global runtime speedup. Next: camera targets and composition checks over longer motion.
