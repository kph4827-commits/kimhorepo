# Auto development 48 — story

Base: 089ba969766a63604759614170363ddb4042a767b072004d1718c6991fd8a7d6

Allow low_angle camera from storyboard and optional unpack job limit. Cache normal v1 shared scene metadata once per scene with independent character lists; v1/v2 equivalence checked. Initial missing test file caused import error; corrected and reran all four successfully.

Changes: video_engine/story_scene_contract.py, video_engine/storyboard.py, tests/test_low_angle_plan_budget.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_low_angle_plan_budget test_indexed_scene_plan test_v1_scalar_plan_copy test_packed_scene_plan

```
test_camera_and_budget (test_low_angle_plan_budget.LowAnglePlanBudget.test_camera_and_budget) ... ok
test_roundtrip_smaller (test_indexed_scene_plan.IndexedPlanTests.test_roundtrip_smaller) ... ok
test_roundtrip_and_mutable_isolation (test_v1_scalar_plan_copy.V1ScalarPlan.test_roundtrip_and_mutable_isolation) ... ok
test_roundtrip (test_packed_scene_plan.PackedPlanTests.test_roundtrip) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.002s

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

Scope: targeted regressions and one actual integration; not full suite, no speed benchmark. Main unchanged. Next: Measure large packed story plans.
