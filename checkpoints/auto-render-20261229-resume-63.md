# render development round 63 — 2026-12-29 KST

Base: 80f1856215c01035c252c81782116aea2cbb94ca4f92e898a0d55493aca16c0f

Geometry-only serialized motion input and optional input byte budget before renderer invocation.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_geometry_only_input test_sparse_motion_input test_geometry_validation_cache

```
test_metadata_omitted (test_geometry_only_input.GeometryOnlyInput.test_metadata_omitted) ... ok
test_omit_reused_pose_rows (test_sparse_motion_input.SparseMotionInput.test_omit_reused_pose_rows) ... ok
test_bone_validation_once (test_geometry_validation_cache.GeometryValidationCache.test_bone_validation_once) ... ok
test_invalid_duplicate_metadata (test_geometry_validation_cache.GeometryValidationCache.test_invalid_duplicate_metadata) ... ok

----------------------------------------------------------------------
Ran 4 tests in 2.462s

OK
GEOMETRY_INPUT full=2203 compact=143
MOTION_INPUT full=559 compact=222
```

Cross-branch integration (combined local sources, no merge):
```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.033s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Scope: targeted tests, no full-suite, subjective visual quality or overall performance benchmark. Pixel comparison uses decoded self-reference, not perceptual validation. Motion byte budget limits serialized input not total process memory. Main unchanged.
