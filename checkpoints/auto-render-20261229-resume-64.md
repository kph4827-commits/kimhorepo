# render round 64 — 2026-12-29 KST

Base: a8027678b9d7669ba5abf5bfdd841a778640cd862a6e0603f4df226904cfbde4

Fuse sparse and geometry-only serialization into one list pass; bound unique geometry validation before Blender.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_unique_geometry_budget test_geometry_only_input test_sparse_motion_input test_geometry_validation_cache

```
test_budget_and_sparse (test_unique_geometry_budget.UniqueGeometryBudget.test_budget_and_sparse) ... ok
test_metadata_omitted (test_geometry_only_input.GeometryOnlyInput.test_metadata_omitted) ... ok
test_omit_reused_pose_rows (test_sparse_motion_input.SparseMotionInput.test_omit_reused_pose_rows) ... ok
test_bone_validation_once (test_geometry_validation_cache.GeometryValidationCache.test_bone_validation_once) ... ok
test_invalid_duplicate_metadata (test_geometry_validation_cache.GeometryValidationCache.test_invalid_duplicate_metadata) ... ok

----------------------------------------------------------------------
Ran 5 tests in 3.107s

OK
GEOMETRY_INPUT full=2203 compact=143
MOTION_INPUT full=559 compact=222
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
