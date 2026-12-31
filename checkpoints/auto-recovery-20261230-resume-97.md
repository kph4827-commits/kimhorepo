# recovery resume 97 — 2026-12-30 KST

Parent: 63f7c43989ee0845284324c843ea750715d84e919fa822c36427ecee5bb41aa2

## Implemented
- `bind_scene_character_assets(cache_root, scene_contract, bindings)` converts the existing story scene contract's cast IDs into a versioned, JSON-ready verified asset plan referenced by portable cache keys. Rejects undeclared/duplicate cast IDs, missing/extra bindings, wrong character identity, corrupt files and aggregate byte overruns. One verification per unique used character; no story timing changes or machine-specific paths.
- Shared cache manifest reader used by both character materialization and scene binding; canonical input identity and reference fingerprint checks maintained. No modifications to other roles' story or rendering code.

## Verification
- PYTHONPATH=.:tests:integration_tests python -m unittest test_character_story_contract test_scene_character_bindings test_character_asset_cache test_preflight_identity_reuse test_unique_render_work test_scene_job_dedup_plan test_verified_job_reuse test_cache_key_reuse test_render_batch_budget test_batch_cache_inspect test_batch_streaming test_cache_hash_budget test_cached_bytes_budget test_cache_miss_budget test_output_budget_cache test_total_output_budget test_verified_snapshot test_render_job_cache test_scene_job_cache test_cache_key_details test_missing_job_budget — 36 passed, 0 failed/skipped, 0.087s, exit 0. py_compile exit 0.
- Real story integration: 2 scenes, 2 characters, 48 frames at 24fps from the pinned story contract (9389838e3670940623cc1b288e619980fdd84352115458c5aa609f1ad4a73772), matching IDs linked to verified CPU preview PNGs. Timings preserved. No video rendered.
- Same 32 scenes, 2 characters, one front PNG each, 5 batches of 30 calls: naive per-scene artifact verification 64 calls vs grouped 2 calls (96.875% reduction), median 5.718 ms vs 0.223 ms, exact scene-to-asset key mapping equal. Hardware/fixture-specific, not video rendering speed. Temporary generated previews removed.
- No paid APIs or model download. No learned AI inference or production mesh/rig validation achieved. Full repository CI and real 1080p/4K integration not executed for this change. PC/mobile uncommitted work unknown.

## Next
Connect a licensed local model, add semantic/multiview and genuine rig/mesh tests, pass verified plan to the renderer; per-scene sample budget allocation and full CI remain open.
