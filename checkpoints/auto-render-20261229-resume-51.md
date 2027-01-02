# Auto development 51 — render

Base: 05982c2e5e0357066c8a1f9473327d8f94ec6bd737591d84863c122ac2a92d6e

Studio three-light preset and optional actual render-count preflight. Reject excessive budget before launching Blender. Real 3-frame sample renders 2, reuses 1; integration renders 2 of 4 repeated poses.

Changes: video_engine/blender_smoke.py, tests/test_studio_render_budget.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_studio_render_budget test_high_angle_rgb_png test_render_presets

```
test_budget_rejects_before_blender (test_studio_render_budget.StudioRenderBudget.test_budget_rejects_before_blender) ... ok
test_studio_light_and_exact_reuse_limit (test_studio_render_budget.StudioRenderBudget.test_studio_light_and_exact_reuse_limit) ... ok
test_actual_high_angle (test_high_angle_rgb_png.HighAngleRGB.test_actual_high_angle) ... ok
test_rgb_png_no_copy (test_high_angle_rgb_png.HighAngleRGB.test_rgb_png_no_copy) ... ok
test_invalid_camera (test_render_presets.RenderPresetTests.test_invalid_camera) ... ok
test_invalid_light (test_render_presets.RenderPresetTests.test_invalid_light) ... ok
test_tracking_requires_motion (test_render_presets.RenderPresetTests.test_tracking_requires_motion) ... ok

----------------------------------------------------------------------
Ran 7 tests in 6.904s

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

Scope: targeted regressions and actual integration; not full suite; no whole-engine timing claim. Main unchanged. Next: Evaluate lighting presets in longer original scenes.
