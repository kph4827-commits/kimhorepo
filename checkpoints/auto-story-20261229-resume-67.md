# story round 67 — 2026-12-29 KST

Base: ce24827cb378b5b4b7ab454d63206df195afa7d05f689ac4975671b344557e4a

Index shot names to selected span indices and support named shot filters in strided frame iteration.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_sparse_shot_selection test_shot_spans test_frame_stride test_span_summary

```
test_sparse_duplicates_and_stride (test_sparse_shot_selection.SparseSelection.test_sparse_duplicates_and_stride) ... ok
test_clipped_spans (test_shot_spans.ShotSpans.test_clipped_spans) ... ok
test_across_boundaries (test_frame_stride.FrameStride.test_across_boundaries) ... ok
test_no_job_expansion (test_span_summary.SpanSummary.test_no_job_expansion) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.007s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 7.034s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_storyboard span rows read 512 selected 2
video_engine.storyboard span rows read 2 selected 2
video_engine.base_arm_ik3d deepcopy calls 7
video_engine.arm_ik3d deepcopy calls 2
video_engine.base_render_job_cache cache verification calls 2
video_engine.render_job_cache cache verification calls 1
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. Threads 1..8 configurable; availability and speed depend on hardware. ROI seam analysis still decodes the whole stream, only pixel comparison is localized. Cache over-budget inspection intentionally fails before digest verification. 64x64 CPU preview and decoded self-reference are not commercial quality verification. Main unchanged.
