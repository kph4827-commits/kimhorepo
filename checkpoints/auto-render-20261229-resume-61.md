# render development round 61 — 2026-12-29 KST

Base: 32ce30e21b19c67c5fdc21b077b2205ff3c8fea8fca3966cb3b6d036c48a6bd8

Plan reuse-source indices once in Python and serialize them to Blender, removing duplicated subprocess lookup.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_reuse_source_plan test_render_geometry_plan test_geometry_validation_cache test_motion_input_compact

```
test_source_map (test_reuse_source_plan.ReuseSourcePlan.test_source_map) ... ok
test_no_blender_and_repeat_policy (test_render_geometry_plan.RenderGeometryPlan.test_no_blender_and_repeat_policy) ... ok
test_bone_validation_once (test_geometry_validation_cache.GeometryValidationCache.test_bone_validation_once) ... ok
test_invalid_duplicate_metadata (test_geometry_validation_cache.GeometryValidationCache.test_invalid_duplicate_metadata) ... ok
test_only_consumed_fields (test_motion_input_compact.CompactMotionInput.test_only_consumed_fields) ... ok

----------------------------------------------------------------------
Ran 5 tests in 3.147s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_planned_render_and_cache_inspect (test_planned_reuse_pipeline.PlannedReusePipeline.test_planned_render_and_cache_inspect) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.499s

OK
PLANNED_REUSE frames=4 rendered=2 source_map=[None,None,0,1] verified_cache_hit=True
```

Scope: targeted tests only, no full-suite, performance benchmark or subjective visual quality validation. Self-reference pixel comparison verifies gate mechanics. Cache inspection verifies file hash, not a cheap existence-only probe. Main unchanged.
