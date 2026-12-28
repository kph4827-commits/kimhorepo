# Run 38 — recovery

Base: 390992ff5b4c25517b77ed8f6ce5020574d70c7ae3cb29d2c2b31a904f833e03

Implemented/lightweight: Batch consumes packed scene plan and motion, expands once, content cache key shared across packed/expanded forms. Actual integration rendered only two A/B variants, third expanded repeat cache hit.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_packed_batch_limits test_cache_hash_budget test_scene_job_cache; exit 0, 4 passed, 0 failed/skipped in selected tests, 0.005s. Other unchanged tests not run. Overlay integration python -m unittest -v test_packed_lightweight_pipeline: 1 passed in 8.497s; actual 160x96 H264 4 frames at 24fps, exact decoded pixels and successful fused delivery. Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: expand representative scene/production integration.
