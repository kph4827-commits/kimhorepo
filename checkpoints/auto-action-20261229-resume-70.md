# action round 70 — 2026-12-29 KST

Base: 28b7caf7c5706a06cdb6f2cd683f912096a28e862eb8b687415ad7b1541e308f

Optional hold frame budget; fast independent canonical pose clones with general deepcopy fallback; validate events before copying.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_hold_copy_fast test_motion_holds test_sparse_hold_events

```
test_alias_fallback (test_hold_copy_fast.HoldFastCopy.test_alias_fallback) ... ok
test_independent_clones_and_budget (test_hold_copy_fast.HoldFastCopy.test_independent_clones_and_budget) ... ok
test_invalid_index (test_motion_holds.MotionHoldsTests.test_invalid_index) ... ok
test_no_recompute (test_motion_holds.MotionHoldsTests.test_no_recompute) ... ok
test_sparse_unsorted_boundaries (test_sparse_hold_events.SparseEvents.test_sparse_unsorted_boundaries) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.002s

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
