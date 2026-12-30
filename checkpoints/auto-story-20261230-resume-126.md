# story resume 126 — 2026-12-30 KST

Parent: be908da0df9db9995e7794562b8f8c71958d694ef3abd5926d5207b27a7a7b1d

## Implementation and actual verification
Opt-in use_localized_static_repairs narrows execution only when original cause is static_run, source identity matches, full nontruncated quality evidence agrees and intervals are valid. Keep original delivery reasons for eligibility; malformed/missing/truncated hints fall back to whole window. Unit fixture: original 12-frame action window would exceed 4-frame budget; localized 4-frame one job passes while reusing two jobs. Actual synthetic H.264 integrated repair below.

- `PYTHONPATH=tests:. python -m unittest -v test_story_scene_contract test_story_continuity`: exit 0; 35 passed, 0 failed, 0 skipped; 0.094 s.
- Combined source compileall: exit 0.
- Cross-workstream actual encoded selective-repair smoke: authored 12-frame 24fps one-scene timeline, three 4-frame 16x16 H.264 synthetic jobs, forced identical frames in middle job. Initial assembly rejected with scene_action_window reason; localized [4,8) instead of [0,12). Re-encoded only replacement 4 frames, reused 2 unchanged jobs, independent verified snapshots using recovery fingerprint/snapshot helpers, remuxed final video without whole-video re-encode, final delivery gate passed and published, original artifacts unchanged, 3 hard-linked staged jobs and zero copy bytes. Runtime 3.533s. This is a synthetic motion/encode test, not 3D artistic quality certification; temporary files deleted.
- Targeted tests; no whole-repo suite, real Android/PC benchmark, trained-model animation or 4K/60fps validation. No paid APIs.

## Next
Apply selective recovery to a rendered original 3D action fixture and preserve original artifact identity.

Dedicated branch only; no main merge.
