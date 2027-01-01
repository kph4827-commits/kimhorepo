# quality round 65 — 2026-12-29 KST

Base: 092c7250e8936865b7ea97c73c6c680fe39d5456f2b72afc26d32c240c72dec6

Optional union fraction of failed timed frames (strict default unchanged); skip structural work on exact RGB matches.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_timed_failure_budget test_timed_mean_mae test_timed_buffer_gate

```
test_union_and_exact_fast_path (test_timed_failure_budget.TimedFailureBudget.test_union_and_exact_fast_path) ... ok
test_mean_gate_and_rgb_no_conversion (test_timed_mean_mae.TimedMeanMAE.test_mean_gate_and_rgb_no_conversion) ... ok
test_mean_and_reuse (test_timed_buffer_gate.TimedBufferGate.test_mean_and_reuse) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.015s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.149s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Actual baseline/current call counts with identical input and original GitHub code:
```
video_engine.base_storyboard tail boundary reads 512
video_engine.storyboard tail boundary reads 10
video_engine.base_blender_smoke RGB conversion calls 2
video_engine.blender_smoke RGB conversion calls 0
video_engine.base_arm_ik3d unsynchronized joint checks 27
video_engine.arm_ik3d unsynchronized joint checks 0
```

Remaining: full regression, branch integration, high-resolution quality and end-to-end performance. PNG budget is checked after render, during inspection; it does not prevent render-time disk use. Timed tolerance is opt-in; mean/gap/coverage policies remain. 64x64 CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
