# recovery development round 53 — 2026-12-29 KST

Base: 4c820b33e66b3ca1a910ef354968bde17fcc10081340e7851d5c93ab9a5e57ee

Opt-in edge threshold included in cache identity; preserve defaults and cache-only behavior.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_edge_filter_cache test_denoise_cache_policy test_cache_only_mode

```
test_cache_policy (test_edge_filter_cache.EdgeFilterCache.test_cache_policy) ... ok
test_opt_in_identity_default_preserved (test_denoise_cache_policy.DenoiseCachePolicy.test_opt_in_identity_default_preserved) ... ok
test_cache_only_miss_does_not_create_or_render (test_cache_only_mode.CacheOnlyMode.test_cache_only_miss_does_not_create_or_render) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.023s

OK
```

Cross-branch integration (local combined sources, no merge):
```
test_render_and_cache (test_edge_filter_pipeline.EdgePipeline.test_render_and_cache) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.953s

OK
EDGE_PIPELINE unique=2 reuse=2 cache_hit=True exact_decode=True
```

Scope: focused tests only; no full-suite or visual-quality validation. Main untouched. Next: continue opt-in efficiency and targeted regression checks.
