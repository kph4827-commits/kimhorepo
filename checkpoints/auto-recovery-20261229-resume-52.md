# Auto development 52 — recovery

Base: 499865ef77b555b463ab3164f5755bd02524b7cebd43a676507c777ff77efa25

Optional median-denoise setting keyed in cache only when enabled, default identity unchanged. Actual denoise cached render verifies repeated pose and quality.

Changes: video_engine/render_job_cache.py, tests/test_denoise_cache_policy.py, integration_tests/test_cpu_denoise_pipeline.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_denoise_cache_policy test_cache_motion_gate test_cache_only_mode test_iter_render_jobs

```
test_opt_in_identity_default_preserved (test_denoise_cache_policy.DenoiseCachePolicy.test_opt_in_identity_default_preserved) ... ok
test_default_key_preserved_and_stricter_gate_separate (test_cache_motion_gate.CacheMotionGate.test_default_key_preserved_and_stricter_gate_separate) ... ok
test_cache_only_miss_does_not_create_or_render (test_cache_only_mode.CacheOnlyMode.test_cache_only_miss_does_not_create_or_render) ... ok
test_incremental_yield_and_cache_resume (test_iter_render_jobs.IncrementalRenderJobs.test_incremental_yield_and_cache_resume) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.013s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_cpu_denoise_pipeline

```
test_filtered_repeated_pose_and_frame_index (test_cpu_denoise_pipeline.CPUDenoisePipeline.test_filtered_repeated_pose_and_frame_index) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.641s

OK
CPU_MEDIAN 2 REUSED 2 FRAMES 4
5000 IK solves, 3 trials, median seconds: 0.11883496600012222 0.069811073999972 exact parity
```

Scope: targeted regressions and actual integration; not full suite. Benchmark IK only. Main unchanged. Next: Extend cache integration with quality policy options.
