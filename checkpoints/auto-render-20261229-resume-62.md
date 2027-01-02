# render development round 62 — 2026-12-29 KST

Base: 309fa55ea94d3e05d211c9a848359acf998566ba753443a03552a3084a54a859

Omit repeated pose rows in Blender input, leaving null placeholders and precomputed source indices; immutable original contract.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_sparse_motion_input test_reuse_source_plan test_geometry_validation_cache

```
test_omit_reused_pose_rows (test_sparse_motion_input.SparseMotionInput.test_omit_reused_pose_rows) ... ok
test_source_map (test_reuse_source_plan.ReuseSourcePlan.test_source_map) ... ok
test_bone_validation_once (test_geometry_validation_cache.GeometryValidationCache.test_bone_validation_once) ... ok
test_invalid_duplicate_metadata (test_geometry_validation_cache.GeometryValidationCache.test_invalid_duplicate_metadata) ... ok

----------------------------------------------------------------------
Ran 4 tests in 2.626s

OK
MOTION_INPUT full=559 compact=222
```

Cross-branch integration (combined local sources, no merge):
```
test_preview_and_cache_coverage (test_preview_cache_pipeline.PreviewCachePipeline.test_preview_and_cache_coverage) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.581s

OK
PREVIEW_CACHE frames=4 rendered=2 input_bytes=280 hits=1 misses=1
```

Scope: targeted tests, not full-suite or subjective visual validation. Input-byte result is a small repeated bimanual pose case, not general rendering performance. Cache inspection hashes files; cached bytes count job requests rather than unique filesystem allocation. Main unchanged.
