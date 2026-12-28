# recovery development round 54 — 2026-12-29 KST

Base: e2a2be9f4cd49af34581dbc9792ced3bed6be905030be1e2c8e5bb7449ebab50

Cache identity includes optional CRF; default keys unchanged, verified cache-only reuse.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_crf_cache test_edge_filter_cache test_cache_only_mode

```
test_cache_policy (test_crf_cache.CRFCache.test_cache_policy) ... ok
test_cache_policy (test_edge_filter_cache.EdgeFilterCache.test_cache_policy) ... ok
test_cache_only_miss_does_not_create_or_render (test_cache_only_mode.CacheOnlyMode.test_cache_only_miss_does_not_create_or_render) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.051s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_encode_and_cache (test_crf_pipeline.CRFPipeline.test_encode_and_cache) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.403s

OK
CRF_PIPELINE crf=28 frames=4 rendered=2 filter_writes=0 cache_hit=True
```

Scope: targeted tests only, no full-suite or subjective visual-quality validation; main unchanged. Next: continue compatible efficiency improvements and targeted regression checks.
