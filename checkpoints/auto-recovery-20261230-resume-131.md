# recovery resume 131 — 2026-12-30 KST

Parent: 375fe988ed478c38951aee78078f6d875271e2287b097612f181ab77e81cf276

## Actual implementation and tests
Enforce required_view_size for materialize_character_assets, scene materialization and scene binding. Generation reuses dimensions from existing PNG validation before publication; cache hit reuses fingerprint validation plus PNG header only, no additional pixel decode for dimension policy. Invalid mixed 16x16/20x16 views rejected before publishing; permissive legacy cache remains immutable but fails strict policy. Actual local procedural fallback generated uniform 128x160 front/side PNGs across two IDs and rebound them. The generation test adapter is local synthetic, not trained AI; dimensions do not certify visual identity. No wall-clock benchmark.

- `PYTHONPATH=tests:. python -m unittest -v test_scene_character_bindings.SceneCharacterBindingTests.test_uniform_character_views_policy_and_cache_reuse test_scene_character_bindings.SceneCharacterBindingTests.test_two_scenes_verify_each_bundle_once_and_preserve_contract test_scene_character_bindings.SceneCharacterBindingTests.test_storycast_generation_and_cache_resume_once_per_identity test_scene_character_bindings.SceneCharacterBindingTests.test_offline_reference_identity_only_resumes_verified_cache test_scene_character_bindings.SceneCharacterBindingTests.test_required_rig_metadata_is_read_once_and_rejects_unlinked_skin`: exit 0; 5 passed, 0 failed, 0 skipped; 0.104 s.
- `python -m compileall -q video_engine/character_asset_cache.py`: source syntax verified in combined command, exit 0.
- Targeted tests, not whole repository; no physical Android/PC, production-quality 4K/60fps or full AI training validation. Temporary media removed. No paid API.

## Next
Add optional authored appearance consistency checks in the local adapter and test a real licensed trained model when provided.

Dedicated branch only; no main merge.
