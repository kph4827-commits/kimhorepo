# recovery checkpoint — 2026-12-31 KST

- Base: f245d3b2b378c01f925b8888998a12ebbce07bc74baf04807e3a071e1900c308
- Changes: Integrate verified local GLB character assets with cache; video_engine/character_asset_cache.py, tests/test_scene_character_bindings.py.
- Test: `PYTHONPATH=tests:. python -m unittest -v test_scene_character_bindings.SceneCharacterBindingTests.test_local_glb_adapter_offline_resume_and_snapshot_protection test_scene_character_bindings.SceneCharacterBindingTests.test_distinct_pixels_detects_reencoded_duplicate_views test_scene_character_bindings.SceneCharacterBindingTests.test_offline_reference_identity_only_resumes_verified_cache test_scene_character_bindings.SceneCharacterBindingTests.test_storycast_generation_and_cache_resume_once_per_identity`
- Exit 0; 4 passed, 0 failed, 0 skipped; unittest .191s. Syntax: compileall passed.
- 3 renderer calls on first materialization -> 0 on cache-only offline resume; source fingerprint and pixel variation checked; fake preview callback used in unit test.
- Full suite/high resolution/GPU not run; PC/mobile uncommitted state unavailable; no paid backend.
- Next: Actual Blender turnaround adapter smoke test and rigged, animated character integration. Not text-to-mesh AI; version profile must change with renderer settings.
