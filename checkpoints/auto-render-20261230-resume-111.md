# Kimho AI render checkpoint 111

Parent: 7d0eb48af8313dbf63e4e0de55aeebcc563d322c72036fc824744ee6d4c73d4e
Date: 2026-12-30 KST

## Change
Add bounded relative camera target offset

Opt-in camera_target_offset shifts camera look target relative to fixed asset span; max 0.25/axis, same lighting and geometry bounds. Original camera unchanged by default. Actual offset shifts pixels and reported target.

## Executed verification
- `python -m compileall -q video_engine tests`: exit 0.
- Initial targeted tests: 5/5 pass; repeated within expanded suite (not double-counted).
- `python -m unittest discover -s tests -v`: all 15 downloaded renderer tests passed, not full repository.

```
----------------------------------------------------------------------
Ran 15 tests in 51.599s

OK
```

Cross-branch local integration on final source: original tiny synthetic morph GLB; verified timeline+asset SHA-256, two 4-frame jobs, 1920x1080 CPU Blender, H.264 concat + silent AAC, 24fps. Temporary assets/videos removed. Fused gate max change .1, context radius 1, boundary ratio 10, dark fraction allowed 1, flicker candidates 8, container A/V tolerance 5ms. No content-level audio alignment or full artistic quality claim.

```json
{"resolution": [1920, 1080], "fps": 24, "frames": 8, "codec": "h264", "jobs": 2, "animation_offsets": [0, 4], "bound_scans": 0, "cache_generations": 1, "cache_hit": true, "animation_timing": {"schema_version": 1, "clips": [{"start_seconds": 0.0, "end_seconds": 0.375}], "unique_time_accessors": 1, "time_keys_checked": 2, "unique_output_accessors": 1, "output_values_checked": 2, "asset_sha256": "9b0aeb991d185e0406c04f80fd84815bb3d0109b71103895b984a867ec42917c"}, "camera_view": "front", "camera_target": [0.29999998211860657, 0.0, 0.25], "scene_review": {"fps": 24, "frames": 8, "sample_rate": 48000, "total_samples": 16000, "windows": [{"scene_id": "scene_7692c3ad3540bb803c020b3a", "start_frame": 0, "end_frame_exclusive": 4, "start_sample": 0, "end_sample_exclusive": 8000}, {"scene_id": "scene_3fc4ccfe745870e2c0d99f71", "start_frame": 4, "end_frame_exclusive": 8, "start_sample": 8000, "end_sample_exclusive": 16000}]}, "av_alignment": {"audio_present": true, "measurable": true, "video_duration_seconds": 0.333333, "audio_duration_seconds": 0.333, "start_offset_ms": 0.0, "end_offset_ms": -0.3329999999999722, "duration_difference_ms": -0.3329999999999722, "passed": true, "reasons": []}, "particle_counts": [[4, 4, 0, 0], [4, 4, 0, 0]], "seam_decode_calls": 1, "seams": {"passed": true, "measurements": [{"frame": 4, "change": 0.0031047251976922454, "passed": true, "context_pairs": 2, "context_mean_change": 0.0008816387022916163, "context_ratio": 3.5215391402648604, "context_limit": 10, "context_passed": true}], "limit": 0.1}, "material_mode": "clay", "lighting_preset": "dramatic", "encoded_bytes": 54802, "seconds": 14.633}
```

No paid API, no main edits; private PC/mobile worktree and full repository tests not verified. Next: automated composition coverage metrics and target keyframes.
