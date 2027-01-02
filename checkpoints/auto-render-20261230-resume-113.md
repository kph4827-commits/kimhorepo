# Kimho AI render checkpoint 113

Parent: 215944dcd677afe0b3126f5680e464be83faf28b88e49cee8d364cf286de4f1f
Date: 2026-12-30 KST

## Change
Preflight orthographic camera coverage using existing bounds

Optional camera_min_margin projects eight corners of existing world-space bounds per frame before rendering; checks image margin and depth clipping. Common camera placement function for orbit/pan; no extra mesh/pose scans. Real strict reject and safe pass; integrated 64 corner checks, min margin .245057. Bounds are trusted/estimated, may not certify every vertex or spark geometry.

## Executed verification
- `python -m compileall -q video_engine tests`: exit 0.
- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_camera_coverage_margin_preflight test_glb_preview.GLBPreviewTests.test_actual_camera_coverage_accepts_safe_and_rejects_strict test_glb_preview.GLBPreviewTests.test_actual_camera_target_track_produces_pan test_glb_preview.GLBPreviewTests.test_fixed_camera_bounds_reuse_exact_framing test_glb_preview.GLBPreviewTests.test_actual_emissive_particle_window_reuses_pool`: selected branch tests only, exit 0.

```
----------------------------------------------------------------------
Ran 5 tests in 20.643s

OK
```

Cross-branch local integration: original synthetic morph+rotation GLB, two 4-frame 1920x1080 CPU Blender jobs, 24fps H.264 concat + silent AAC. Temporary video/assets removed. Gate .05 camera margin, .1 seam change, context radius 1 and ratio override 10, scene mean change .1, static fraction 1, static run 3, dark fraction allowed 1, flicker candidates 8 and container A/V tolerance 5ms. Not a full artistic quality or audio content sync claim.

```json
{"resolution": [1920, 1080], "fps": 24, "frames": 8, "codec": "h264", "jobs": 2, "animation_offsets": [0, 4], "bound_scans": 0, "cache_generations": 1, "cache_hit": true, "animation_timing": {"schema_version": 1, "clips": [{"start_seconds": 0.0, "end_seconds": 0.375}], "unique_time_accessors": 1, "time_keys_checked": 2, "unique_output_accessors": 2, "output_values_checked": 10, "output_scalar_values_read": 10, "rotation_quaternions_checked": 2, "clip_channel_paths": [["rotation", "weights"]], "clip_channel_counts": [2], "asset_sha256": "eb9a65477a920bd33e02bd7fa883050b2d437cc7a60364e239a33cd4a86d95cb"}, "camera_view": "front", "camera_targets": [[[-0.040160298347473145, 0.0, 0.25], [0.060875460505485535, 0.0, 0.25], [0.1619112193584442, 0.0, 0.25], [0.2629469633102417, 0.0, 0.25]], [[0.2629469633102417, 0.0, 0.25], [0.3639827072620392, 0.0, 0.25], [0.46501845121383667, 0.0, 0.25], [0.5660542249679565, 0.0, 0.25]]], "particle_bounds": [{"schema_version": 1, "bounds": [[1.1500000000000001, -0.2525311702328163, 0.11175880609887826], [1.5258938885605364, 0.2195250188074292, 0.5712099439011218]], "visible_particle_rows": 8, "active_frames": 2}, {"schema_version": 1, "bounds": [[1.1500000000000001, -0.2525311702328163, 0.11175880609887826], [1.5258938885605364, 0.2195250188074292, 0.5712099439011218]], "visible_particle_rows": 8, "active_frames": 2}], "camera_bounds": [[-1, -1, -1], [1.5258938885605364, 1, 1.5]], "camera_coverage": [{"frames_checked": 4, "corners_checked": 32, "min_margin": 0.24505687270040133, "required_margin": 0.05}, {"frames_checked": 4, "corners_checked": 32, "min_margin": 0.24505687270040133, "required_margin": 0.05}], "merged_particle_bounds": {"schema_version": 1, "camera_bounds": [[-1, -1, -1], [1.5258938885605364, 1, 1.5]], "visible_particle_rows": 16, "active_frames_sum": 4, "windows": 2}, "scene_motion": [{"start_frame": 0, "end_frame_exclusive": 4, "pairs": 3, "static_pairs": 2, "max_static_run": 1, "mean_change": 0.0030695041219505636, "static_fraction": 0.6666666666666666, "scene_id": "scene_7692c3ad3540bb803c020b3a"}, {"start_frame": 4, "end_frame_exclusive": 8, "pairs": 3, "static_pairs": 0, "max_static_run": 0, "mean_change": 0.0038806367926114203, "static_fraction": 0.0, "scene_id": "scene_3fc4ccfe745870e2c0d99f71"}], "scene_review": {"fps": 24, "frames": 8, "sample_rate": 48000, "total_samples": 16000, "windows": [{"scene_id": "scene_7692c3ad3540bb803c020b3a", "start_frame": 0, "end_frame_exclusive": 4, "start_sample": 0, "end_sample_exclusive": 8000}, {"scene_id": "scene_3fc4ccfe745870e2c0d99f71", "start_frame": 4, "end_frame_exclusive": 8, "start_sample": 8000, "end_sample_exclusive": 16000}]}, "av_alignment": {"audio_present": true, "measurable": true, "video_duration_seconds": 0.333333, "audio_duration_seconds": 0.333, "start_offset_ms": 0.0, "end_offset_ms": -0.3329999999999722, "duration_difference_ms": -0.3329999999999722, "passed": true, "reasons": []}, "particle_counts": [[4, 4, 0, 0], [4, 4, 0, 0]], "seam_decode_calls": 1, "seams": {"passed": true, "measurements": [{"frame": 4, "change": 0.003184178442467522, "passed": true, "context_pairs": 2, "context_mean_change": 0.002816641702977488, "context_ratio": 1.1304875728785486, "context_limit": 10, "context_passed": true}], "limit": 0.1}, "material_mode": "clay", "lighting_preset": "dramatic", "encoded_bytes": 53440, "seconds": 17.409}
```

No paid API. Main unchanged; full repository suite, PC/mobile private worktrees and long-form animation not verified. No global speed benchmark. Next: projected subject coverage on larger rigged models.
