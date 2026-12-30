# recovery resume 132 — 2026-12-30 KST

Parent: e310e23f1c64f3d8c66a53a70c76e77950a60b3dc11e43dd852046d1a1355ed1

## Implementation and verification
Opt-in require_distinct_views rejects exact duplicate PNG SHA-256 content before publication and on verified legacy cache reuse; scene generation and binding propagate policy. Uses already-computed asset fingerprints, no additional pixel decode on cache binding. Actual local procedural fallback produced three distinct front/side/back views for each tested character; duplicate synthetic generator rejected, permissive legacy bundle preserved. Exact-byte uniqueness is not visual/semantic identity, and generator fixture is not trained AI.

- `PYTHONPATH=tests:. python -m unittest -v test_scene_character_bindings.SceneCharacterBindingTests.test_distinct_view_fingerprints_reject_duplicate_images_without_extra_decode test_scene_character_bindings.SceneCharacterBindingTests.test_uniform_character_views_policy_and_cache_reuse test_scene_character_bindings.SceneCharacterBindingTests.test_two_scenes_verify_each_bundle_once_and_preserve_contract test_scene_character_bindings.SceneCharacterBindingTests.test_storycast_generation_and_cache_resume_once_per_identity test_scene_character_bindings.SceneCharacterBindingTests.test_offline_reference_identity_only_resumes_verified_cache`: exit 0; 5 passed, 0 failed, 0 skipped; 0.079 seconds.
- Combined source compileall: exit 0. 
- Cross-workstream smoke (local temporary directory, namespace imports from five pinned/edited branch work copies): authored 25-frame storyboard and replayed cleared prop, generated 3 procedural 128x160 PNG character views (not trained AI, not the rendered mesh), 40 visible spark rows / pool 4, original triangular test GLB, CPU Blender 25 frames at 64x64, H.264 24fps, minimum camera margin 0.10003945309510281, FFmpeg cadence passed. Detected static spans [[0,1],[2,6],[7,18],[19,23]]; this is diagnostic, not a final visual quality pass. Actual runtime 4.165s; temporary media removed. No full HD/4K, device or production character animation test.
- Targeted regression only; no whole-repository suite or paid APIs.

## Next
Add separate perceptual consistency policy or real local licensed model adapter when available, without treating symmetry as a defect.

Dedicated branch only; no main merge.
