# Auto development 50 — story

Base: 1ebe402b8f275d98baeb656c536fe0b9cc462cb4028d3b69ac7e7a7275f402a9

High_angle camera contract and monotonic ShotTimeline.iter_at sweep. 500 shots, 10000 ordered queries, 5-trial median binary lookup 0.042342s versus sweep 0.007755s; exact result parity. Parallel load may affect timings.

Changes: video_engine/storyboard.py, tests/test_timeline_stream_lookup.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_timeline_stream_lookup test_shot_timeline_lookup test_low_angle_plan_budget test_scene_job_budget; extra test_packed_scene_plan test_indexed_scene_plan test_dialogue_window_budget

```
test_stream_matches_random_access (test_timeline_stream_lookup.TimelineStream.test_stream_matches_random_access) ... ok
test_binary_lookup_matches_linear_boundaries (test_shot_timeline_lookup.TimelineLookup.test_binary_lookup_matches_linear_boundaries) ... ok
test_camera_and_budget (test_low_angle_plan_budget.LowAnglePlanBudget.test_camera_and_budget) ... ok
test_budget_rejects_before_allocating_jobs (test_scene_job_budget.SceneJobBudget.test_budget_rejects_before_allocating_jobs) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.040s

OK
test_roundtrip (test_packed_scene_plan.PackedPlanTests.test_roundtrip) ... ok
test_roundtrip_smaller (test_indexed_scene_plan.IndexedPlanTests.test_roundtrip_smaller) ... ok
test_exact_limit_and_split (test_dialogue_window_budget.DialogueWindowBudget.test_exact_limit_and_split) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.044s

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

Scope: targeted and selected expanded regression tests plus actual integration; not full suite. Benchmark only timeline lookup. Main unchanged. Next: Compare streaming timeline in story pipeline.
