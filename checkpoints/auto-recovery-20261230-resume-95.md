# recovery resume 95 — 2026-12-30 KST

Parent: f1c6d0e218973d6dfb44ae3fa567f27a68641d67b1877aa5957ff878bd3e22ed

## Implemented
- Share cheap batch identity between read-only planning and cold-cache work preflight; repeated windows reuse their prepared inputs and key, while distinct camera/orbit phases retain independent identities. Default per-request artifact verification, preflight limits, and result counters remain unchanged.
- Repair existing streaming test double to return the required cache_hit field; baseline 94 reproduced KeyError before fix.
- Regression tests cover repeated identity, distinct orbit phase and malformed metadata rejection before output.

## Verification
- PYTHONPATH=.:tests python -m unittest test_preflight_identity_reuse test_unique_render_work test_scene_job_dedup_plan test_verified_job_reuse test_cache_key_reuse test_render_batch_budget test_batch_cache_inspect test_batch_streaming test_cache_hash_budget test_cached_bytes_budget test_cache_miss_budget test_output_budget_cache test_total_output_budget test_verified_snapshot test_render_job_cache test_scene_job_cache test_cache_key_details test_missing_job_budget — 26 passed, 0 failed/skipped, 0.068s, exit 0. The initial expanded run failed on the pre-existing streaming test; after correcting its mock all passed. py_compile exit 0.
- Same 32 repeated 24-frame jobs, 64x64, sample=1, verified snapshot cache hits, mock renderer; 7 batches of 50 calls each: prepare and identity hash calls each 32 -> 1; median 2.696 -> 0.721 ms/call (~73.3% reduction); manifest equality checked. This is planning/cache overhead, not real render speed.
- Dependencies extracted from pinned render 2e552bc4ce9eaaa2fba7a919bd948416c74b663761fae1f9402b27a57cd5b75d, action 9910c6790dcafa48a0a799ed56f77c39346455e834b48a61f72b09e3afe76120, story 9389838e3670940623cc1b288e619980fdd84352115458c5aa609f1ad4a73772, quality 996d48f98ae0fa7261ee4d09c44ac048237170b26a48daa2d3734e64f9f816e0. No external model or paid API. Full CI and new Blender video rendering not run for this cache-only change.

## Next
Implement versioned character-generation adapter and verified asset cache; then plan per-scene sample allocation and integration tests with cooperating renderer.
