# Auto development 51 — quality

Base: 7224d6dff07d498c6cc198c248e74f358cfc8c6f5498db3c0de8a37095ec5a4d

Skip RGB conversion in temporal and luminance paths; same diagnostic results for RGBA. Optional mean non-cut-motion gate flags excessive measured movement, not perceptual quality. RGB 3-frame test skips conversion in both passes.

Changes: video_engine/temporal_quality.py, tests/test_temporal_rgb_motion_gate.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_temporal_rgb_motion_gate test_temporal_quality test_fused_inspection test_luminance_buffer_reuse

```
test_rgb_copy_elimination_and_motion_gate (test_temporal_rgb_motion_gate.TemporalRGBGate.test_rgb_copy_elimination_and_motion_gate) ... ok
test_all_cuts (test_temporal_quality.TemporalTests.test_all_cuts) ... ok
test_cut_static_motion (test_temporal_quality.TemporalTests.test_cut_static_motion) ... ok
test_invalid (test_temporal_quality.TemporalTests.test_invalid) ... ok
test_equivalent_and_one_decode (test_fused_inspection.FusedInspectionTests.test_equivalent_and_one_decode) ... ok
test_buffers_reused_and_level_exact (test_luminance_buffer_reuse.LuminanceBufferReuse.test_buffers_reused_and_level_exact) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.098s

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

Scope: targeted regressions and actual integration; not full suite; no whole-engine timing claim. Main unchanged. Next: Measure HD frame inspection memory.
