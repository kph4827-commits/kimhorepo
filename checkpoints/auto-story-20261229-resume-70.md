# story round 70 — 2026-12-29 KST

Base: f6ac38a411fbafbaac7989f977a6c1d452c3527e2655681eaafb76a00ff882a6

Orbit camera authored support, indexed transition selection intersected with shot/camera filters through span/batch/job APIs.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_transition_filter test_camera_selection test_sparse_shot_selection test_span_summary

```
test_combine_filters (test_transition_filter.TransitionFilter.test_combine_filters) ... ok
test_combined_selection_and_override (test_camera_selection.CameraSelection.test_combined_selection_and_override) ... ok
test_sparse_duplicates_and_stride (test_sparse_shot_selection.SparseSelection.test_sparse_duplicates_and_stride) ... ok
test_no_job_expansion (test_span_summary.SpanSummary.test_no_job_expansion) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.006s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.386s

OK
BOUNDED_PREVIEW frames=4 rendered=4 input_bytes=823 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code or mirrored IK equivalent:
```
video_engine.base_decoded_quality square calls 4 mask calls 4 mae 63.75
video_engine.decoded_quality square calls 1 mask calls 1 mae 63.75
explicit mirrored IK solves 5
reused mirror IK solves 0 equivalent True
```

Remaining: full regression, main integration, high-resolution quality, whole-system performance benchmark. Orbit is a fixed arc and cannot reuse static geometry frames because camera changes. RGB byte budget applies only to the LRU, not peak image/process memory. Mirroring does not model new asymmetric motion. Dry-run groups are intended work, not cache hits. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
