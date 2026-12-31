# recovery round 65 — 2026-12-29 KST

Base: 2ae16f45d2f84be60b12509f8e5ec3073a69f5526c1afd1ef68eb44e0a2c95b7

Optional read-only missing-job budget stops unnecessary cache checks immediately.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_missing_job_budget test_cached_bytes_budget test_batch_cache_inspect

```
test_early_missing_gate (test_missing_job_budget.MissingJobBudget.test_early_missing_gate) ... ok
test_budget_and_single_key (test_cached_bytes_budget.CachedBytesBudget.test_budget_and_single_key) ... ok
test_coverage (test_batch_cache_inspect.BatchCacheInspect.test_coverage) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.019s

OK
MISS_CACHE_KEYS before=4 after=2
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.149s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Actual baseline/current call counts with identical input and original GitHub code:
```
video_engine.base_storyboard tail boundary reads 512
video_engine.storyboard tail boundary reads 10
video_engine.base_blender_smoke RGB conversion calls 2
video_engine.blender_smoke RGB conversion calls 0
video_engine.base_arm_ik3d unsynchronized joint checks 27
video_engine.arm_ik3d unsynchronized joint checks 0
```

Remaining: full regression, branch integration, high-resolution quality and end-to-end performance. PNG budget is checked after render, during inspection; it does not prevent render-time disk use. Timed tolerance is opt-in; mean/gap/coverage policies remain. 64x64 CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
