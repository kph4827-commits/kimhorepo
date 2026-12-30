# Kimho AI recovery checkpoint 119

Parent: cf3ab9fcc0590c1ab76e26b212a00cb30f1c82fa83a789b4fc2a6f7d146628a1
Date: 2026-12-30 KST

## Change
Validate animation output payloads and rotation quaternions

Earlier pending strict output cardinality, finite channels and existing manifest digest binding. Current rotation checks enforce unit key quaternions (only middle entries of cubic triples, not derivatives); shared accessors cached, actual scalar scan cap 2M. Two rotation keys validated in real synthetic GLB, no full skeletal pose certification.

Prior local checkpoint checkpoints/auto-recovery-20261230-resume-118.md had not advanced remote HEAD; preserve it as an intermediate record and commit both rounds' source changes together without overwriting unrelated files.

## Executed verification in current run
- `python -m compileall -q video_engine tests`: exit 0.
- `python -m unittest discover -s tests -v`: all downloaded selected/expanded tests, exit 0.

```
----------------------------------------------------------------------
Ran 23 tests in 0.219s

OK
```

Final source integration: original synthetic GLB with morph+rotation animation, verified asset hash, two 4-frame jobs, CPU Blender and FFmpeg H.264 concat at 1920x1080, 24fps, silent AAC. Temporary assets/videos removed. Quality gate max change .1, context radius 1, boundary ratio override 10, scene mean change max .1, dark fraction allowed 1, flicker count 8, container A/V tolerance 5ms. No content-level audio synchronization or artistic quality claim.

```json
{"resolution": [1920, 1080], "fps": 24, "frames": 8, "codec": "h264", "jobs": 2, "animation_offsets": [0, 4], "bound_scans": 0, "cache_generations": 1, "cache_hit": true, "animation_timing": {"schema_version": 1, "clips": [{"start_seconds": 0.0, "end_seconds": 0.375}], "unique_time_accessors": 1, "time_keys_checked": 2, "unique_output_accessors": 2, "output_values_checked": 10, "output_scalar_values_read": 10, "rotation_quaternions_checked": 2, "asset_sha256": "eb9a65477a920bd33e02bd7fa883050b2d437cc7a60364e239a33cd4a86d95cb"}, "camera_view": "front", "camera_targets": [[[-0.040160298347473145, 0.0, 0.25], [0.060875460505485535, 0.0, 0.25], [0.1619112193584442, 0.0, 0.25], [0.2629469633102417, 0.0, 0.25]], [[0.2629469633102417, 0.0, 0.25], [0.3639827072620392, 0.0, 0.25], [0.46501845121383667, 0.0, 0.25], [0.5660542249679565, 0.0, 0.25]]], "particle_bounds": [{"schema_version": 1, "bounds": [[1.1500000000000001, -0.2525311702328163, 0.11175880609887826], [1.5258938885605364, 0.2195250188074292, 0.5712099439011218]], "visible_particle_rows": 8, "active_frames": 2}, {"schema_version": 1, "bounds": [[1.1500000000000001, -0.2525311702328163, 0.11175880609887826], [1.5258938885605364, 0.2195250188074292, 0.5712099439011218]], "visible_particle_rows": 8, "active_frames": 2}], "camera_bounds": [[-1, -1, -1], [1.5258938885605364, 1, 1.5]], "scene_motion": [{"start_frame": 0, "end_frame_exclusive": 4, "pairs": 3, "mean_change": 0.0030695041219505636, "scene_id": "scene_7692c3ad3540bb803c020b3a"}, {"start_frame": 4, "end_frame_exclusive": 8, "pairs": 3, "mean_change": 0.0038806367926114203, "scene_id": "scene_3fc4ccfe745870e2c0d99f71"}], "scene_review": {"fps": 24, "frames": 8, "sample_rate": 48000, "total_samples": 16000, "windows": [{"scene_id": "scene_7692c3ad3540bb803c020b3a", "start_frame": 0, "end_frame_exclusive": 4, "start_sample": 0, "end_sample_exclusive": 8000}, {"scene_id": "scene_3fc4ccfe745870e2c0d99f71", "start_frame": 4, "end_frame_exclusive": 8, "start_sample": 8000, "end_sample_exclusive": 16000}]}, "av_alignment": {"audio_present": true, "measurable": true, "video_duration_seconds": 0.333333, "audio_duration_seconds": 0.333, "start_offset_ms": 0.0, "end_offset_ms": -0.3329999999999722, "duration_difference_ms": -0.3329999999999722, "passed": true, "reasons": []}, "particle_counts": [[4, 4, 0, 0], [4, 4, 0, 0]], "seam_decode_calls": 1, "seams": {"passed": true, "measurements": [{"frame": 4, "change": 0.003184178442467522, "passed": true, "context_pairs": 2, "context_mean_change": 0.002816641702977488, "context_ratio": 1.1304875728785486, "context_limit": 10, "context_passed": true}], "limit": 0.1}, "material_mode": "clay", "lighting_preset": "dramatic", "encoded_bytes": 53440, "seconds": 17.816}
```

No paid API, no main edits; full repo, PC/mobile uncommitted changes, long-form output and whole-engine speed unverified. Next: actual interpolation/rig output semantics on larger examples.
