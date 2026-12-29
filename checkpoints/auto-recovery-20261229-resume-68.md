# recovery round 68 — 2026-12-29 KST

Base: b9866d71c08a1e746aa8b912cc12949e79db5ebc45f2818a9c2b102d731e20d7

Forward render/encode threads and PNG cache size into versioned render cache inputs; omit defaults for backward cache identity.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_resource_cache test_repeat_cache_option test_cached_bytes_budget

```
test_defaults_and_resource_identity (test_resource_cache.ResourceCache.test_defaults_and_resource_identity) ... ok
test_opt_in_preserves_default_cache_identity (test_repeat_cache_option.RepeatCacheOption.test_opt_in_preserves_default_cache_identity) ... ok
test_budget_and_single_key (test_cached_bytes_budget.CachedBytesBudget.test_budget_and_single_key) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.007s

OK
MISS_CACHE_KEYS before=4 after=2
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.455s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_arm_ik3d vector validations 8
video_engine.arm_ik3d vector validations 5
video_engine.base_decoded_quality ROI boundary calculations 12
video_engine.decoded_quality ROI boundary calculations 4
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. PNG LRU tradeoff: 3 cached frames instead of 2 reduces repeated decoding on 3-way alternating sample, increases memory cap; defaults unchanged. Camera filter refers to authored camera, override changes output only. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
