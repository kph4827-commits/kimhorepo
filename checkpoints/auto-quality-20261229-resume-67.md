# quality round 67 — 2026-12-29 KST

Base: 218b37819d77b474ddcf7b842653564039c73e460cecd037a49a7cb6b9d78946

Optional seam ROI and reusable difference buffer for decoded RGB comparisons.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_seam_roi_buffer test_clip_seams test_sparse_seam_conversion

```
test_region_and_buffer (test_seam_roi_buffer.SeamROI.test_region_and_buffer) ... ok
test_sudden_cut (test_clip_seams.SeamTests.test_sudden_cut) ... ok
test_only_adjacent_frames_converted (test_sparse_seam_conversion.SparseSeams.test_only_adjacent_frames_converted) ... ok

----------------------------------------------------------------------
Ran 3 tests in 1.014s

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
