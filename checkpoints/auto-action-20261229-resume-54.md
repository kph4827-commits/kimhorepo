# Auto development 54 — action

Base: 94ebd644c45b2926e89e7674cf85b7478f1eb3eadde59a0e8aeaeda36c392035

Bounded 16-entry recurring-target pose cache; actual test five alternating targets needs two solver calls instead of five (60% reduction). Uniform IK supports linear easing while default smooth remains exact.

Changes: video_engine/arm_ik3d.py, tests/test_recurring_pose_cache.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_recurring_pose_cache test_static_target_reuse test_motion_optimized test_linear_motion_easing

```
test_repeated_nonadjacent_targets (test_recurring_pose_cache.RecurringPoseCache.test_repeated_nonadjacent_targets) ... ok
test_uniform_linear (test_recurring_pose_cache.RecurringPoseCache.test_uniform_linear) ... ok
test_held_target_only_solved_once (test_static_target_reuse.StaticTargetReuse.test_held_target_only_solved_once) ... ok
test_invalid_length (test_motion_optimized.OptimizedMotionTests.test_invalid_length) ... ok
test_matches_public_solver (test_motion_optimized.OptimizedMotionTests.test_matches_public_solver) ... ok
test_linear_vs_smooth_and_endpoint (test_linear_motion_easing.LinearEasing.test_linear_vs_smooth_and_endpoint) ... ok
test_moving_shoulder_uses_same_easing (test_linear_motion_easing.LinearEasing.test_moving_shoulder_uses_same_easing) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.002s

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

Scope: targeted regressions and actual integration; not full suite; no whole-engine timing claim. Main unchanged. Next: Benchmark cache effectiveness over repeated motions.
