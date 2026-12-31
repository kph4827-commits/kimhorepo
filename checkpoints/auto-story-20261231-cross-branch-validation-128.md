# Cross-branch integration validation — 2026-12-31 KST

This intentionally explicit integration script uses five separately checked out and verified branches. It is not a default unit-test discovery target. Do not merge or overwrite other teams' files to run it. Set RENDER, ACTION, QUALITY, RECOVERY, STORY to absolute worktree paths at these commits:

- render: 5e87a26274a75b8ea80af877be656aa2a94099f6864b48e164aa18f60091b121
- action: 01c58ecfedf438b877d2c3e74699bdcd319b8181de123115eb78be6e22ed2bbd
- quality: 801bfeee5bb9c1ca9939c68dde618e8808fada18c9d99d3705dba52da5e78fd7
- recovery: 4831607f90d29e39e657dbd29749745f33d2433525bc5c54bfa1145bef0d9dbc
- story: 80bc9a52c6553ded6700f371476c4b383496c0ed59902afdd9e6a882474e4d99

Requires Python, Pillow, Blender (CPU), FFmpeg/ffprobe. Original synthetic GLB test fixture from render/tests/test_glb_preview.py; no external assets/models or paid API.

```sh
PYTHONPATH="$RENDER/tests:$RENDER:$ACTION:$QUALITY:$RECOVERY:$STORY" python -u "$STORY/tests/integration/verify_cross_branch_localized_glb_repair.py"
```

Actual command from staged source snapshot: `PYTHONPATH=jan1dev/render/tests:jan1dev/render:jan1dev/action:jan1dev/quality:jan1dev/recovery:jan1dev/story python -u jan1dev/integration_smoke.py` — exit 0, 1 integration pass, 0 failures/skips, 17.990s. Exact script content retained; all 15 changed source/test/checkpoint files were remotely re-read and matched local source.

- Original fixture: one deterministic generation call, repeated request cache hit, two distinct test PNG views. This is NOT actual trained AI character generation.
- 64x64, 24fps, 12 output frames in three 4-frame jobs. Actual renders 2+1+2=5, reused 7. Fixed-camera evaluated geometry bounds verified and fed to exact-window pose/particle camera plan (empty particle events; no skin rig).
- Initial assembly refused publication: combined static_run/insufficient_motion action failure, complete span [4,8).
- Repair: 4/12 frames selected (66.7% fewer timeline frames than full-window retry); 3 actual renders, 1 exact reuse; 2 original jobs reused, original fingerprints preserved. Final actual decoded quality gate passed and published the candidate. Temporary outputs automatically removed.
- No audio, 1080p/4K, GPU/model training, rig deformation, visual commercial quality or PC/mobile sync tested. Full suites not run.

Next: repeat integration with a licensed original articulated CPU/generated mesh; texture, expression and action deformation tests; explicit quality/performance benchmarks at larger resolution, and safe review/merge coordination.
