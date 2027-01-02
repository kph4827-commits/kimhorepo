# Kimho AI render checkpoint 108

Parent: 19e663b3b46bc033d55b0ce0fd37b23defd4b2eac1e29c6ea8d2d5c340301bd7
Date: 2026-12-30 KST

## Change
Add bounded studio soft and dramatic lighting presets

Three fixed lighting presets; same three lamp objects and camera bounds; preflight rejects unsupported values. Actual 64x64 images differ across all three presets with identical framing.

## Executed verification
- `python -m compileall -q video_engine tests`: exit 0.
- `python -m unittest discover -s tests -v`: selected branch tests only.

```
----------------------------------------------------------------------
Ran 9 tests in 36.025s

OK
```

Cross-branch local smoke with the five updated modules, original tiny synthetic morph-animated GLB, local CPU Blender + FFmpeg, 1920x1080/24fps 3 frames. Temporary MP4 removed on exit. This is a bounded engineering test, not a full production animation or training run. Quality gate allowed dark fraction 1 and flicker count 2, seam thresholds .1 and .2; format and seam checks passed.

```json
{"resolution": [1920, 1080], "fps": 24, "frames": 3, "codec": "h264", "unique_rgb_frames": 3, "bound_scans": 0, "particle_counts": [4, 4, 0], "cache_generations": 1, "cache_hit": true, "shading_vertices": 6, "animation_offset": 1, "seam_decode_calls": 1, "lighting_preset": "dramatic", "normal": [1.0, 0.0, 0.0], "shading_pairs": 1, "seams": {"passed": true, "measurements": [{"frame": 1, "change": 0.001619519965908174, "passed": true, "limit": 0.1}, {"frame": 2, "change": 0.0029367712620027436, "passed": true, "limit": 0.2}], "limit": 0.1}, "encoded_bytes": 22401, "seconds": 6.096}
```

No paid model/API. Main unchanged; private PC/mobile worktree and full repository suite not inspected. No claims of speedup beyond measured scan counts. Next: improve material-aware lighting; do not infer artistic quality from pixels.
