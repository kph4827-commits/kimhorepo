# recovery resume 133 — 2026-12-30 KST

Parent: ff8253a44961ef4cb078d47a4286da79d4303d649b73d02685bda4a8d93384e3

## Implementation and actual verification
Opt-in require_distinct_view_pixels computes canonical RGBA SHA-256 over bounded 64-row stripes including image dimensions, independent of PNG compression/metadata. Generation reuses existing verified image load; strict cache hits necessarily decode, default byte-fingerprint path remains unchanged. Two byte-distinct PNG files with identical decoded pixels rejected before publication and during strict cache reuse. Actual local procedural generator produced three distinct views per character; scene binding verified both characters. This is exact pixel equality, not perceptual or identity certification; no trained model.

- `PYTHONPATH=tests:. python -m unittest -v test_scene_character_bindings.SceneCharacterBindingTests.test_distinct_pixels_detects_reencoded_duplicate_views test_scene_character_bindings.SceneCharacterBindingTests.test_distinct_view_fingerprints_reject_duplicate_images_without_extra_decode test_scene_character_bindings.SceneCharacterBindingTests.test_uniform_character_views_policy_and_cache_reuse test_scene_character_bindings.SceneCharacterBindingTests.test_two_scenes_verify_each_bundle_once_and_preserve_contract test_scene_character_bindings.SceneCharacterBindingTests.test_offline_reference_identity_only_resumes_verified_cache`: exit 0; 5 passed, 0 failed, 0 skipped; 0.270 s.
- Combined source compileall: exit 0.
- Cross-workstream actual encoded selective-repair smoke: authored 12-frame 24fps one-scene timeline, three 4-frame 16x16 H.264 synthetic jobs, forced identical frames in middle job. Initial assembly rejected with scene_action_window reason; localized [4,8) instead of [0,12). Re-encoded only replacement 4 frames, reused 2 unchanged jobs, independent verified snapshots using recovery fingerprint/snapshot helpers, remuxed final video without whole-video re-encode, final delivery gate passed and published, original artifacts unchanged, 3 hard-linked staged jobs and zero copy bytes. Runtime 3.533s. This is a synthetic motion/encode test, not 3D artistic quality certification; temporary files deleted.
- Targeted tests; no whole-repo suite, real Android/PC benchmark, trained-model animation or 4K/60fps validation. No paid APIs.

## Next
Add optional perceptual-quality adapter only with explicit calibrated thresholds and real licensed model evidence.

Dedicated branch only; no main merge.
