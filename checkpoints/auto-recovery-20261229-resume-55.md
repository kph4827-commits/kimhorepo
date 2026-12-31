# recovery development round 55 — 2026-12-29 KST

Base: a7a10ac6faf277589ee11e0077b58155033ded378514c1c01b0af1c8e25ca428

Include optional encoding preset in render-cache identity; preserve default keys.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_preset_cache test_crf_cache test_cache_only_mode

```
test_cache_identity (test_preset_cache.PresetCache.test_cache_identity) ... ok
test_cache_policy (test_crf_cache.CRFCache.test_cache_policy) ... ok
test_cache_only_miss_does_not_create_or_render (test_cache_only_mode.CacheOnlyMode.test_cache_only_miss_does_not_create_or_render) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.005s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_packed_render_and_cache (test_preset_pipeline.PresetPipeline.test_packed_render_and_cache) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.773s

OK
PRESET_PIPELINE frames=4 rendered=2 preset=veryfast cache_hit=True mean_timing_error_ms=0
```

Scope: targeted tests only; no full-suite or subjective visual comparison; no benchmark of preset speed. Main unchanged. Next: compatible efficiency improvements and targeted regression checks.
