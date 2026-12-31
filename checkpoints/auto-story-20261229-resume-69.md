# story round 69 — 2026-12-29 KST

Base: e3dabf97ff7e07feb45aad39b99731ccb302a9d0310ef7bc7b3e6ae9c78a3d76

Side-profile authored camera support; hybrid sparse timestamp binary search with dense sequential sweep.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_sparse_time_seek test_timeline_stream_lookup test_timeline_query_budget test_camera_selection

```
test_jump_and_side_camera (test_sparse_time_seek.SparseTimeSeek.test_jump_and_side_camera) ... ok
test_stream_matches_random_access (test_timeline_stream_lookup.TimelineStream.test_stream_matches_random_access) ... ok
test_sparse_tail (test_timeline_query_budget.TimelineQueryBudget.test_sparse_tail) ... ok
test_combined_selection_and_override (test_camera_selection.CameraSelection.test_combined_selection_and_override) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.049s

OK
TAIL_BOUNDARY_READS 10
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.893s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_storyboard boundary reads 526
video_engine.storyboard boundary reads 26
video_engine.base_blender_smoke PNG decodes cache2 9
video_engine.blender_smoke PNG decodes cache2 4
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. Verified cache snapshot reuse is opt-in; repeated requested bytes still count, and default re-verification preserved. PNG reuse trusts stat identity in the private render directory. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
