# Kimho AI story checkpoint 108

Parent: 5939a08967f0b19ec902f01327b3985b824318693cb75ef735677fa604c7f315
Date: 2026-12-30 KST

## Change
Reject animation clip overruns before job compilation

Optional clip_frames metadata validates full scene range including offset before compiling; exact boundary passes, overrun and invalid metadata fail. Existing render job output unchanged.

## Executed verification
- `python -m compileall -q video_engine tests`: exit 0.
- `python -m unittest discover -s tests -v`: selected branch tests only.

```
----------------------------------------------------------------------
Ran 15 tests in 0.004s

OK
```

Cross-branch local smoke with the five updated modules, original tiny synthetic morph-animated GLB, local CPU Blender + FFmpeg, 1920x1080/24fps 3 frames. Temporary MP4 removed on exit. This is a bounded engineering test, not a full production animation or training run. Quality gate allowed dark fraction 1 and flicker count 2, seam thresholds .1 and .2; format and seam checks passed.

```json
{"resolution": [1920, 1080], "fps": 24, "frames": 3, "codec": "h264", "unique_rgb_frames": 3, "bound_scans": 0, "particle_counts": [4, 4, 0], "cache_generations": 1, "cache_hit": true, "shading_vertices": 6, "animation_offset": 1, "seam_decode_calls": 1, "lighting_preset": "dramatic", "normal": [1.0, 0.0, 0.0], "shading_pairs": 1, "seams": {"passed": true, "measurements": [{"frame": 1, "change": 0.001619519965908174, "passed": true, "limit": 0.1}, {"frame": 2, "change": 0.0029367712620027436, "passed": true, "limit": 0.2}], "limit": 0.1}, "encoded_bytes": 22401, "seconds": 6.096}
```

No paid model/API. Main unchanged; private PC/mobile worktree and full repository suite not inspected. No claims of speedup beyond measured scan counts. Next: derive clip length from validated asset metadata rather than authored length.
