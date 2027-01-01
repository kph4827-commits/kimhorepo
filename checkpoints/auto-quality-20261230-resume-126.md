# quality resume 126 — 2026-12-30 KST

Parent: 55e3ef4da802ec645e8af50fe767aa7c504d54f806ee394973bbb2ae872c2f49

## Implementation and actual verification
Opt-in action_static_span_limit (1..32) records violating half-open static subranges per action window using its own static threshold in existing one-pass decode. Original full repair windows and delivery reasons remain intact; localized hints emitted only for static-only complete nontruncated failures. Actual 12-frame 16x16 H.264 fixture: two localized spans [0,3),[7,10) with one decode. Cap=1 correctly suppresses hint and flags truncation. No HD timing claim.

- `PYTHONPATH=tests:. python -m unittest -v test_decoded_quality test_temporal_quality`: exit 0; 12 passed, 0 failed, 0 skipped; 3.561 s.
- Combined source compileall: exit 0.
- Cross-workstream actual encoded selective-repair smoke: authored 12-frame 24fps one-scene timeline, three 4-frame 16x16 H.264 synthetic jobs, forced identical frames in middle job. Initial assembly rejected with scene_action_window reason; localized [4,8) instead of [0,12). Re-encoded only replacement 4 frames, reused 2 unchanged jobs, independent verified snapshots using recovery fingerprint/snapshot helpers, remuxed final video without whole-video re-encode, final delivery gate passed and published, original artifacts unchanged, 3 hard-linked staged jobs and zero copy bytes. Runtime 3.533s. This is a synthetic motion/encode test, not 3D artistic quality certification; temporary files deleted.
- Targeted tests; no whole-repo suite, real Android/PC benchmark, trained-model animation or 4K/60fps validation. No paid APIs.

## Next
Measure selective action recovery on a moving 3D character clip, not just synthetic pixels.

Dedicated branch only; no main merge.
