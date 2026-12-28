# Auto development 48 — recovery

Base: 954c1ce3c98e5830c75df84492d9cfc1d03ba64ab8667bfda82cfe22f8a6f327

Forward explicit nondefault motion quality threshold into renderer/cache key; default identity preserved. Actual cache hit avoids second render, stricter threshold gets independent cache.

Changes: video_engine/render_job_cache.py, tests/test_cache_motion_gate.py, integration_tests/test_low_angle_pipeline.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_cache_motion_gate test_scene_job_cache test_repeat_cache_option

```
test_default_key_preserved_and_stricter_gate_separate (test_cache_motion_gate.CacheMotionGate.test_default_key_preserved_and_stricter_gate_separate) ... ok
test_slice_and_hit (test_scene_job_cache.SceneJobCacheTests.test_slice_and_hit) ... ok
test_opt_in_preserves_default_cache_identity (test_repeat_cache_option.RepeatCacheOption.test_opt_in_preserves_default_cache_identity) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.021s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_low_angle_pipeline

```
test_low_angle_cached_motion (test_low_angle_pipeline.LowAnglePipeline.test_low_angle_cached_motion) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.951s

OK
LOW_ANGLE low_angle CACHE_HIT True SSIM 1.0
```

Scope: targeted regressions and one actual integration; not full suite, no speed benchmark. Main unchanged. Next: Extend cache integration for camera policies.
