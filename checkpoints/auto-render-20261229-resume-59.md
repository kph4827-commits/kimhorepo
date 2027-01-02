# render development round 59 — 2026-12-29 KST

Base: 1fb84e56f819094a1c2b96ef7bbe326d57340574bb1e2bca8b71f00503aa5b71

Validate coordinates on each pose, cache bone length checks by unique geometry; reuse geometry keys for render preflight.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_geometry_validation_cache test_render_pose_metadata_reuse

```
test_bone_validation_once (test_geometry_validation_cache.GeometryValidationCache.test_bone_validation_once) ... ok
test_invalid_duplicate_metadata (test_geometry_validation_cache.GeometryValidationCache.test_invalid_duplicate_metadata) ... ok
test_metadata_changes_do_not_render_identical_geometry (test_render_pose_metadata_reuse.RenderMetadataReuse.test_metadata_changes_do_not_render_identical_geometry) ... ok

----------------------------------------------------------------------
Ran 3 tests in 5.010s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_render_direct_and_resume (test_direct_jobs_pipeline.DirectJobsPipeline.test_render_direct_and_resume) ... ok

----------------------------------------------------------------------
Ran 1 test in 6.331s

OK
DIRECT_JOBS frames=5 jobs=2 rendered=4 validated_geometries=4 bytes=4660 hits=2
```

Scope: targeted tests only, no full-suite, performance benchmark or subjective visual quality validation. PSNR self-reference verifies mechanics. Total-byte policy leaves already verified earlier jobs available for resume; not a transactional batch or temporary storage cap. Direct jobs contain render fields, not dialogue/transition contracts. Main unchanged.
