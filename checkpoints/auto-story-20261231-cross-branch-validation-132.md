# Cross-branch balanced denoised character integration — 2026-12-31 KST

Separate checked-out role sources, verified before this test; no merge:
- render: b5f90060f5cd2b0d3557a32c6074ea7c5bc6e3c51437712101b6bd0d311de75a
- action: 865e24b252c5e054d6fceb7df933492285c112bbd068163e2e40706d903cf2db
- quality: 47b5ab9456e77fa288e513a85257c842e81cb0c110e30d16e3efff9eb82b018a
- recovery: f245d3b2b378c01f925b8888998a12ebbce07bc74baf04807e3a071e1900c308
- story: 237948be76748e44c6a18abc6139dd932fb09c25de085aa619c4169610b73162

Explicit integration test reuses original rig fixture in verify_rigged_character_pipeline.py (prior test committed on story branch). Python/Pillow, Blender CPU, FFmpeg/ffprobe. No external/downloaded model, paid API, or music. Set RENDER, ACTION, QUALITY, RECOVERY and STORY to above worktree roots.

```sh
PYTHONPATH="$RENDER:$ACTION:$QUALITY:$RECOVERY:$STORY" python -u "$STORY/tests/integration/verify_balanced_denoised_character.py"
```

Actual command: `PYTHONPATH=dec31third/render:dec31third/action:dec31third/quality:dec31third/recovery:dec31third/story python -u dec31third/story/tests/integration/verify_balanced_denoised_character.py` — 1 pass, exit 0, 0 fail/skip, 8.632s. `python -m compileall -q dec31third` exit 0 before integration.

- Story-designed original test rig; authored color and alpha coverage and distinct synthetic views verified, 1 generation / 1 cache hit, rig/skin and required Smile and joint timing verified with asset SHA.
- Job allocation 3+1 -> 2+2 frames; both jobs actually rendered (96x96, 24fps, 1 sample, portable CPU median denoise), 2 distinct skeleton states and 2 RGB frames per job. Actual evaluated geometry and fixed camera coverage verified. Adaptively sampled weak contact particle rows 16 -> 4 (75% fewer) in this representative synthetic sequence. Assembled 4 frames without video re-encoding; final decoded gate passed, measured peak near-white luma area 0.0. Temporary files cleaned by test.
- Does not establish commercial-grade aesthetic quality. Test rig is a triangle with one joint and one morph; synthetic views are not a trained generator or verified 3D texture matching. No audio, 1080p/4K, GPU, real device sync, full unrelated suite. Native OIDN unavailable; portable CPU filter verified as documented in render checkpoint 132.

Next: substantial original articulated textured model adapter, actual action motion and sound, larger resolution test, perceptual multi-view identity and production-quality assessment. Keep role boundaries and safe review/merge.
