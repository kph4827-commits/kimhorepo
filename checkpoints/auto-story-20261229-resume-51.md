# Auto development 51 — story

Base: 012a011d117c1f176ec88e1492f143edddabc3a536cec81f878b035fb09cbf2e

Cumulative frame range and streaming frame iteration APIs match existing scene contract rounding. Preflight bounded frame count and no per-frame list.

Changes: video_engine/storyboard.py, tests/test_timeline_frame_iteration.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_timeline_frame_iteration test_timeline_stream_lookup test_story_scene_contract

```
test_matches_scene_contract_rounding (test_timeline_frame_iteration.TimelineFrameIteration.test_matches_scene_contract_rounding) ... ok
test_stream_matches_random_access (test_timeline_stream_lookup.TimelineStream.test_stream_matches_random_access) ... ok
test_stable_ids_and_timing (test_story_scene_contract.SceneContractTests.test_stable_ids_and_timing) ... ok
test_unknown_timing_and_continuity (test_story_scene_contract.SceneContractTests.test_unknown_timing_and_continuity) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.004s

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

Scope: targeted regressions and actual integration; not full suite; no whole-engine timing claim. Main unchanged. Next: Integrate frame iterator into longer shot planning.
