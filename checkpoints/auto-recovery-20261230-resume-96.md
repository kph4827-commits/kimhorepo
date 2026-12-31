# recovery resume 96 — 2026-12-30 KST

Parent: ed3117496c21468a358206de655225a1d340e1fc873be1ed995e59d00ebdbde7

## Implemented — character generation integration
- `video_engine.character_asset_cache.materialize_character_assets`: versioned character request bound to story-compatible character ID, text, seed, model identity/version, requested views, outfit color and exact local reference fingerprint. Backend callable generates PNG views or PNG views plus GLB; validated assets are atomically published and reused by exact identity, with bounded I/O and failure-closed fingerprints. Model licensing and availability are the backend caller's responsibility.
- Bundled CPU procedural preview: actual 128x160 front/side/back PNGs with deterministic appearance and consistent palette. No model inference, prompt understanding, reference-image understanding or real rigged mesh generation in this fallback.
- External adapter validates requested PNG decoding, reference PNG/JPEG/WebP, and basic GLB container/mesh metadata. Does not certify topology, textures, rig or artistic quality. Existing story IDs can be passed directly; no modifications to other roles.
- API example: `materialize_character_assets(cache_root, "character_hero", "original explorer", 42, outfit_color="#326e99")`. For a separately licensed backend supply model_id, model_version, generator(request, private_output_dir, reference_path), and optionally dimension="3d".

## Verification
- PYTHONPATH=.:tests python -m unittest test_character_asset_cache test_preflight_identity_reuse test_unique_render_work test_scene_job_dedup_plan test_verified_job_reuse test_cache_key_reuse test_render_batch_budget test_batch_cache_inspect test_batch_streaming test_cache_hash_budget test_cached_bytes_budget test_cache_miss_budget test_output_budget_cache test_total_output_budget test_verified_snapshot test_render_job_cache test_scene_job_cache test_cache_key_details test_missing_job_budget — 32 passed, 0 failed/skipped, 0.172s, exit 0. py_compile exit 0.
- 6 new character tests: 3-view PNG consistency/cache reuse, seed/version identity changes, supplied test backend and local image reference, corruption and byte limits, invalid output/reference mutation/path traversal, test backend's GLB triangle container with mesh metadata. Actual CPU procedural previews, not AI-generated 3D characters.
- Same 20 generated 3-view sheets, identical request per cold/warm pair: median 6.395 ms vs 0.203 ms, verified manifests equal. Latest sheet total 3,408 asset bytes; temporary outputs removed using TemporaryDirectory. Timings are fixture/hardware-specific, not model inference time.
- No paid API, external model downloads, production 3D render or full repository CI. Other roles' source unchanged; uncommitted PC/mobile work not visible.

## Next
Connect a licensed local model to the adapter; validate semantic and multi-view identity, rig and texture completeness; pass exact asset identities to the renderer's scene contract and perform representative animated 3D integration. Extend per-scene sample budgeting.
