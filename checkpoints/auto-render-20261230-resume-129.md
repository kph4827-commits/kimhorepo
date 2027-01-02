# render resume 129 — 2026-12-30 KST

Parent: e00a111d27b8e2ac95084c9d71a4d1d42b3bbfc3bc4bb757151b6ae5825fa121

## Implementation and actual verification
Opt-in reuse_static_frames only for static assets with no animation, expression or particle tracks. Reuses the previous PNG for identical consecutive camera state using local hard link or copy fallback; full output frame count, format and validation preserved. Actual 4-frame 64x64 CPU Blender H.264 24fps fixture: 4 -> 2 actual render calls, 2 reused frames; FFmpeg decoded RGB bytes exactly identical. Dynamic inputs reject at preflight. No full pipeline speed claim.

- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.StaticFrameReuseTests test_glb_preview.GLBPreviewTests.test_actual_camera_target_track_produces_pan test_glb_preview.GLBPreviewTests.test_actual_turntable_h264_import_once`: exit 0; 4 passed, 0 failed, 0 skipped; 16.426 s.
- Combined source compileall: exit 0.
- Cross-workstream actual encoded selective-repair smoke: authored 12-frame 24fps one-scene timeline, three 4-frame 16x16 H.264 synthetic jobs, forced identical frames in middle job. Initial assembly rejected with scene_action_window reason; localized [4,8) instead of [0,12). Re-encoded only replacement 4 frames, reused 2 unchanged jobs, independent verified snapshots using recovery fingerprint/snapshot helpers, remuxed final video without whole-video re-encode, final delivery gate passed and published, original artifacts unchanged, 3 hard-linked staged jobs and zero copy bytes. Runtime 3.533s. This is a synthetic motion/encode test, not 3D artistic quality certification; temporary files deleted.
- Targeted tests; no whole-repo suite, real Android/PC benchmark, trained-model animation or 4K/60fps validation. No paid APIs.

## Next
Allow explicit static/hold state from scene job planning; do not reuse dynamic character frames.

Dedicated branch only; no main merge.
