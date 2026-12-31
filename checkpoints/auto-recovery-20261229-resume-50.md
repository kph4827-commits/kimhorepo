# Auto development 50 — recovery

Base: 551c5e53b2ac1ac6acbbf36deb77f32ceaa18741535f4f8905c97052ce584843

Cache-only mode skips render on miss and does not create root, revalidates hash on hit and rejects tampering; batch and single APIs preserve default cache behavior. Actual 4-frame cache hit and timed comparison exact.

Changes: video_engine/render_job_cache.py, tests/test_cache_only_mode.py, integration_tests/test_high_angle_cache_only_pipeline.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_cache_only_mode test_cache_motion_gate test_cache_key_reuse test_batch_streaming; extra test_stage_artifact test_cache_hash_budget test_render_batch_budget

```
test_cache_only_miss_does_not_create_or_render (test_cache_only_mode.CacheOnlyMode.test_cache_only_miss_does_not_create_or_render) ... ok
test_default_key_preserved_and_stricter_gate_separate (test_cache_motion_gate.CacheMotionGate.test_default_key_preserved_and_stricter_gate_separate) ... ok
test_hit_key_once (test_cache_key_reuse.CacheKeyReuse.test_hit_key_once) ... ok
test_mutation_rejected (test_cache_key_reuse.CacheKeyReuse.test_mutation_rejected) ... ok
test_prepare_interleaves_materialize (test_batch_streaming.BatchStreamingTests.test_prepare_interleaves_materialize) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.019s

OK
test_limits (test_stage_artifact.StageArtifactTests.test_limits) ... ok
test_resume_validation (test_stage_artifact.StageArtifactTests.test_resume_validation) ... ok
test_batch_reuses_identical_job (test_cache_hash_budget.CacheBudgetTests.test_batch_reuses_identical_job) ... ok
test_one_hash_per_miss_or_hit (test_cache_hash_budget.CacheBudgetTests.test_one_hash_per_miss_or_hit) ... ok
test_preflight_stops_before_render (test_render_batch_budget.RenderBatchBudget.test_preflight_stops_before_render) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.011s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_high_angle_cache_only_pipeline

```
test_linear_high_angle_cache_hit_and_timed_quality (test_high_angle_cache_only_pipeline.HighAngleCacheOnlyPipeline.test_linear_high_angle_cache_hit_and_timed_quality) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.765s

OK
HIGH_ANGLE_CACHED True MEAN_MAE 0.0
500 shots, 10000 ordered queries, 5 trials, median seconds: 0.04234167399999933 0.007755204999966736
```

Scope: targeted and selected expanded regression tests plus actual integration; not full suite. Benchmark only timeline lookup. Main unchanged. Next: Add resumable batch metadata with cache-only mode.
