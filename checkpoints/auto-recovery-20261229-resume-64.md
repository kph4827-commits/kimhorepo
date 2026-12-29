# recovery round 64 — 2026-12-29 KST

Base: e9f555a0812fef3092745a81a9ad54cf9e7c5f921850e4645cac1e6ab641d1d3

Reuse one cache key for read-only misses; bound aggregate cached bytes.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_cached_bytes_budget test_batch_cache_inspect test_shared_batch_preflight

```
test_budget_and_single_key (test_cached_bytes_budget.CachedBytesBudget.test_budget_and_single_key) ... ok
test_coverage (test_batch_cache_inspect.BatchCacheInspect.test_coverage) ... ok
test_common_budget (test_shared_batch_preflight.SharedBatchPreflight.test_common_budget) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.006s

OK
MISS_CACHE_KEYS before=4 after=2
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.747s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Actual baseline/current call counts from GitHub base sources and modified local sources:
```
video_engine.base_arm_ik3d validator_calls 15
video_engine.arm_ik3d validator_calls 9
video_engine.base_render_job_cache key_calls 4
video_engine.render_job_cache key_calls 2
```

Remaining: larger render-quality and performance benchmarks, full regression and branch integration into main. This is a bounded 64x64 CPU preview and decoded self-reference, not perceptual quality validation or proof of full system speedup. Main not modified.
