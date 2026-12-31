# story round 64 — 2026-12-29 KST

Base: ff725b9574ff1b4794b15181759dcbb3a5d652a69532d48e5ae0a4266f2c78ba

Precompute immutable shot name membership index; optional per-shot frame summary.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_shot_summary test_selected_frame_budget test_render_job_summary

```
test_selected_shot_totals (test_shot_summary.ShotSummary.test_selected_shot_totals) ... ok
test_selected_budget (test_selected_frame_budget.SelectedFrameBudget.test_selected_budget) ... ok
test_summary_and_filter (test_render_job_summary.RenderJobSummary.test_summary_and_filter) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.001s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.747s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Actual baseline/current call counts from GitHub base sources and modified local sources:
```
video_engine.base_arm_ik3d validator_calls 15
video_engine.arm_ik3d validator_calls 9
video_engine.base_render_job_cache key_calls 4
video_engine.render_job_cache key_calls 2
```

Remaining: larger render-quality and performance benchmarks, full regression and branch integration into main. This is a bounded 64x64 CPU preview and decoded self-reference, not perceptual quality validation or proof of full system speedup. Main not modified.
