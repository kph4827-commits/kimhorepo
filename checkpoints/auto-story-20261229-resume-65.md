# story round 65 — 2026-12-29 KST

Base: 1e437f5c0b304c9874274a212aabbe3f96e951553956513e16f9733c0502efe3

Binary seek first timestamp before linear sweep; optional streaming query count limit.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_timeline_query_budget test_timeline_stream_lookup test_shot_timeline_lookup

```
test_sparse_tail (test_timeline_query_budget.TimelineQueryBudget.test_sparse_tail) ... ok
test_stream_matches_random_access (test_timeline_stream_lookup.TimelineStream.test_stream_matches_random_access) ... ok
test_binary_lookup_matches_linear_boundaries (test_shot_timeline_lookup.TimelineLookup.test_binary_lookup_matches_linear_boundaries) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.007s

OK
TAIL_BOUNDARY_READS 10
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
