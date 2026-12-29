# story round 66 — 2026-12-29 KST

Base: 6b141c203c4e4259401883f822f7fa7067072ec0741c8bea770bededabee4ca6

Compute render summary directly from preflight shot spans; optional transition frame counts; preserve bounds.

Focused tests (final exit 0): PYTHONPATH=.:tests python -m unittest -v test_span_summary test_render_job_summary test_shot_summary test_batch_minimum test_batch_count_budget

```
test_no_job_expansion (test_span_summary.SpanSummary.test_no_job_expansion) ... ok
test_summary_and_filter (test_render_job_summary.RenderJobSummary.test_summary_and_filter) ... ok
test_selected_shot_totals (test_shot_summary.ShotSummary.test_selected_shot_totals) ... ok
test_tail_and_preflight (test_batch_minimum.BatchMinimum.test_tail_and_preflight) ... ok
test_preflight (test_batch_count_budget.BatchCountBudget.test_preflight) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.007s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.987s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured call counts, identical input and original GitHub code:
```
video_engine.base_decoded_quality region mean calls 8
video_engine.decoded_quality region mean calls 4
video_engine.base_storyboard job dicts 12 jobs reported 12
video_engine.storyboard job dicts 0 jobs reported 12
video_engine.base_arm_ik3d unsynchronized conversion joint checks 18
video_engine.arm_ik3d unsynchronized conversion joint checks 0
```

Remaining: full regression, main integration, high-resolution quality and end-to-end performance benchmark. Hardlink avoids copy only on supported same-filesystem paths; fallback copy preserved. Activity limits optional, not perceptual scoring. 64x64 CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
