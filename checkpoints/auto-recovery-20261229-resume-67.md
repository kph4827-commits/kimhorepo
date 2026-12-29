# recovery round 67 — 2026-12-29 KST

Base: caa81251905e006e95917c6260ce742b0a4c40bf69c1666cf06d44f17482e6e6

Apply remaining aggregate cache byte budget before artifact hashing; optional unique missing key budget for duplicate-job planning.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_early_cache_bytes test_cached_bytes_budget test_missing_job_budget test_cache_key_details

```
test_budget_before_hash_and_unique_missing (test_early_cache_bytes.EarlyCacheBytes.test_budget_before_hash_and_unique_missing) ... ok
test_budget_and_single_key (test_cached_bytes_budget.CachedBytesBudget.test_budget_and_single_key) ... ok
test_early_missing_gate (test_missing_job_budget.MissingJobBudget.test_early_missing_gate) ... ok
test_repeat_key_and_preflight (test_cache_key_details.CacheKeyDetails.test_repeat_key_and_preflight) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.010s

OK
MISS_CACHE_KEYS before=4 after=2
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 7.034s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_storyboard span rows read 512 selected 2
video_engine.storyboard span rows read 2 selected 2
video_engine.base_arm_ik3d deepcopy calls 7
video_engine.arm_ik3d deepcopy calls 2
video_engine.base_render_job_cache cache verification calls 2
video_engine.render_job_cache cache verification calls 1
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. Threads 1..8 configurable; availability and speed depend on hardware. ROI seam analysis still decodes the whole stream, only pixel comparison is localized. Cache over-budget inspection intentionally fails before digest verification. 64x64 CPU preview and decoded self-reference are not commercial quality verification. Main unchanged.
