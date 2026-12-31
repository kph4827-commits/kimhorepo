# Auto development 52 — story

Base: 466052c1c1a4f779519d2a3175bc360d0d0cfc27c85168521c3c40c4992341d7

Reusable frame-index shot lookup via binary search on cumulative rounded frame intervals, same half-open ranges as streamed shot frames. Validates total frame budget.

Changes: video_engine/storyboard.py, tests/test_frame_timeline_index.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_frame_timeline_index test_timeline_frame_iteration test_shot_timeline_lookup

```
test_random_lookup_matches_stream (test_frame_timeline_index.FrameTimelineIndex.test_random_lookup_matches_stream) ... ok
test_matches_scene_contract_rounding (test_timeline_frame_iteration.TimelineFrameIteration.test_matches_scene_contract_rounding) ... ok
test_binary_lookup_matches_linear_boundaries (test_shot_timeline_lookup.TimelineLookup.test_binary_lookup_matches_linear_boundaries) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.002s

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

Scope: targeted regressions and actual integration; not full suite. Benchmark IK only. Main unchanged. Next: Integrate indexed frame lookup in story consumers.
