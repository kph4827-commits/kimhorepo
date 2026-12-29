# recovery resume 98 — 2026-12-30 KST

Parent: d2f1fc01e09bb2dcf5a3b4d802a1175adc99ae3703b8b4174cb1ab23dc64bae6

## Implemented
- Optional required_dimension ("2d"/"3d") on verified character scene bindings. A 3D consumer can fail closed rather than silently accept CPU-generated 2D previews. Default behavior and existing contract fields unchanged.
- Actual Blender/FFmpeg integration regression test for shared cold-cache preflight: duplicated requests produce one 64x64 H.264 clip at 24fps, 4 frames, and one verified cache hit. Fixture renders existing procedural motion, not the new generated character.
- Expanded previous checks: valid 2D dimension constraint, refused 3D binding for a 2D preview, refused invalid required dimension.

## Verification
- PYTHONPATH=.:tests:integration_tests python -m unittest test_scene_character_bindings test_character_story_contract test_character_asset_cache test_shared_render_preflight_smoke test_preflight_identity_reuse test_unique_render_work — 16 passed, 0 failed/skipped, 3.073s, exit 0. py_compile exit 0.
- Real representative 3D pipeline smoke: 64x64, 24 fps, 4 frames, H.264 using Blender/FFmpeg/ffprobe; 1 renderer call for 2 identical requests, 1 cache hit, identical verified manifests, 2.965s. Previous ad hoc invocation also passed (4.235s); no comparable speed claim. Temporary test clips cleaned by TemporaryDirectory. No generated character in render.
- Earlier expanded run for 97: 36/36 passed; not additive to current test count. No full repository CI or 1080p/4K rendering in this run. No paid API or downloaded AI model.

## Next
Connect a licensed local 3D generator adapter, validate real mesh topology/rig/textures and semantic multi-view identity, render an actual generated character via collaborator renderer, and implement per-scene sample budgeting. Full CI before production merge.
