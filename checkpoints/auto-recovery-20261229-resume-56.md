# recovery development round 56 — 2026-12-29 KST

Base: ce643097f8b02dfb890cb73a833f960b9444b5738baa32e2997aee81d7be5f1c

Optional adaptive sampling threshold included in cache identity; default keys preserved.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_adaptive_cache test_preset_cache test_cache_only_mode

```
test_cache_identity (test_adaptive_cache.AdaptiveCache.test_cache_identity) ... ok
test_cache_identity (test_preset_cache.PresetCache.test_cache_identity) ... ok
test_cache_only_miss_does_not_create_or_render (test_cache_only_mode.CacheOnlyMode.test_cache_only_miss_does_not_create_or_render) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.022s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_adaptive_render_and_cache (test_adaptive_pipeline.AdaptivePipeline.test_adaptive_render_and_cache) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.626s

OK
ADAPTIVE_PIPELINE frames=4 rendered=2 noise_threshold=.2 cache_hit=True bad_frame_fraction=0
```

Scope: targeted tests only. No full-suite, subjective visual quality or adaptive savings benchmark; main unchanged. Next: compatible efficiency improvements and targeted regression checks.
