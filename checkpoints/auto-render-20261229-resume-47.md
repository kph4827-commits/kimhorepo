# Auto development 47 — render

Base: b7074282e18fb0f1b95de5ecd7cc8da69584e3d553cada6fdb563041e7a31a60

Cache the current primary+secondary joint key once per pose in opt-in reuse; add configurable minimum motion threshold. Actual bimanual three-frame test renders 2 of 3, reuses 1; invalid policy rejected.

Changes: video_engine/blender_smoke.py, tests/test_bimanual_reuse_threshold.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_bimanual_reuse_threshold test_render_pose_metadata_reuse test_bimanual_render_validation

```
test_invalid_threshold (test_bimanual_reuse_threshold.BimanualReuseThreshold.test_invalid_threshold) ... ok
test_secondary_geometry_drives_render (test_bimanual_reuse_threshold.BimanualReuseThreshold.test_secondary_geometry_drives_render) ... ok
test_metadata_changes_do_not_render_identical_geometry (test_render_pose_metadata_reuse.RenderMetadataReuse.test_metadata_changes_do_not_render_identical_geometry) ... ok
test_bad_secondary_joint (test_bimanual_render_validation.BimanualValidation.test_bad_secondary_joint) ... ok
test_mismatched_count (test_bimanual_render_validation.BimanualValidation.test_mismatched_count) ... ok

----------------------------------------------------------------------
Ran 5 tests in 8.715s

OK
```

Representative cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_repeat_pose_pipeline

```
test_repeat_pose_output_parity (test_repeat_pose_pipeline.RepeatPosePipeline.test_repeat_pose_output_parity) ... ok

----------------------------------------------------------------------
Ran 1 test in 11.124s

OK
MOTION_INPUT_BYTES 553 465
PNG_DECODES [4, 2] LUMA_PARITY True
COPY_PROBES 2
PAIR_DIFFS [3, 1] STREAM_COPY True COPY_EXACT True
RENDER_COUNTS [4, 2] EXACT True SSIM 1.0 ASSEMBLED 8 INPUT_HASHES 2 PROBES_INCL_OUTPUT 2
```

Scope: targeted tests + representative integration, not full suite; no runtime speed benchmark. Main unchanged. Next: Measure multi-arm geometry-key and larger render runtime.
