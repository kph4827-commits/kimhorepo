# Auto development 49 — render

Base: 1a3c93be4e57bdcb20971dc49159f4e7ad6a24189b51ed7b06adecdec9498197

Duel tracking camera uses the mean of both shoulders and hands, requires secondary motion, remains compatible with exact geometry reuse. Actual 3-frame bimanual render reused 1 frame and rendered 2.

Changes: video_engine/blender_smoke.py, tests/test_duel_tracking_render.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_duel_tracking_render test_low_angle_render test_render_presets

```
test_bimanual_tracking_reuses_static_frames (test_duel_tracking_render.DuelTrackingRender.test_bimanual_tracking_reuses_static_frames) ... ok
test_secondary_required (test_duel_tracking_render.DuelTrackingRender.test_secondary_required) ... ok
test_actual_low_angle (test_low_angle_render.LowAngleRender.test_actual_low_angle) ... ok
test_invalid_camera (test_render_presets.RenderPresetTests.test_invalid_camera) ... ok
test_invalid_light (test_render_presets.RenderPresetTests.test_invalid_light) ... ok
test_tracking_requires_motion (test_render_presets.RenderPresetTests.test_tracking_requires_motion) ... ok

----------------------------------------------------------------------
Ran 6 tests in 5.647s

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

Scope: targeted regressions and one actual integration; not whole suite. Benchmark is lookup only, not rendering speed. Main unchanged. Next: Validate more moving-subject composition.
