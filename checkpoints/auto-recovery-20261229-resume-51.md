# Auto development 51 — recovery

Base: e2d9f6f762f2c31014cf20f806d66f08061d80ef0b00292af11516cfedb4857a

Incremental batch iterator yields verified clip as soon as complete, preserves list wrapper and preflight. Early stop then resume reuses first cache entry. Optional actual render count forwarded and cache-keyed.

Changes: video_engine/render_job_cache.py, tests/test_iter_render_jobs.py, integration_tests/test_studio_budget_pipeline.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_iter_render_jobs test_batch_streaming test_batch_preflight test_cache_only_mode

```
test_incremental_yield_and_cache_resume (test_iter_render_jobs.IncrementalRenderJobs.test_incremental_yield_and_cache_resume) ... ok
test_prepare_interleaves_materialize (test_batch_streaming.BatchStreamingTests.test_prepare_interleaves_materialize) ... ok
test_invalid_late_job_no_render (test_batch_preflight.BatchPreflightTests.test_invalid_late_job_no_render) ... ok
test_cache_only_miss_does_not_create_or_render (test_cache_only_mode.CacheOnlyMode.test_cache_only_miss_does_not_create_or_render) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.009s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_studio_budget_pipeline

```
test_studio_repeated_pose_budget (test_studio_budget_pipeline.StudioBudgetPipeline.test_studio_repeated_pose_budget) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.952s

OK
STUDIO_RENDER 2 REUSED 2 FRAMES 4
```

Scope: targeted regressions and actual integration; not full suite; no whole-engine timing claim. Main unchanged. Next: Extend incremental monitoring and resume.
