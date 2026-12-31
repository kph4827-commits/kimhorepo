# Auto development 49 — recovery

Base: 30e7deb6a0816fdb3363f106b2b4f80329e6e20db0e78739481eff16abf71d00

Configurable batch job and total frame budgets rejected before a renderer is called; cap input iterator at max_jobs+1. Existing interleaved materialization/cache identity unchanged.

Changes: video_engine/render_job_cache.py, tests/test_render_batch_budget.py, integration_tests/test_duel_tracking_pipeline.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_render_batch_budget test_batch_preflight test_batch_streaming test_packed_batch_limits

```
test_preflight_stops_before_render (test_render_batch_budget.RenderBatchBudget.test_preflight_stops_before_render) ... ok
test_invalid_late_job_no_render (test_batch_preflight.BatchPreflightTests.test_invalid_late_job_no_render) ... ok
test_prepare_interleaves_materialize (test_batch_streaming.BatchStreamingTests.test_prepare_interleaves_materialize) ... ok
test_oversized_rejected_before_expansion (test_packed_batch_limits.PackedBatchLimitTests.test_oversized_rejected_before_expansion) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.006s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_duel_tracking_pipeline

```
test_bimanual_story_render_and_seam (test_duel_tracking_pipeline.DuelTrackingPipeline.test_bimanual_story_render_and_seam) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.566s

OK
DUEL_TRACKING {'frames': 2, 'passed': True, 'seams': [{'frame': 1, 'change': 0.0654778773488562, 'passed': True}]}
500 shots, 10000 identical queries, 3 trials, median seconds: 0.15840616299988142 0.012389046999942366
```

Scope: targeted regressions and one actual integration; not whole suite. Benchmark is lookup only, not rendering speed. Main unchanged. Next: Add safe per-batch resume diagnostics.
