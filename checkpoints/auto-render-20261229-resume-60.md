# render development round 60 — 2026-12-29 KST

Base: e061a3c88428f58e324f81e8568bb2d97d23a3450d50e9335e662e5e26550573

Extract reusable render geometry planner without launching Blender; verify actual render count matches plan.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_render_geometry_plan test_geometry_validation_cache

```
test_no_blender_and_repeat_policy (test_render_geometry_plan.RenderGeometryPlan.test_no_blender_and_repeat_policy) ... ok
test_bone_validation_once (test_geometry_validation_cache.GeometryValidationCache.test_bone_validation_once) ... ok
test_invalid_duplicate_metadata (test_geometry_validation_cache.GeometryValidationCache.test_invalid_duplicate_metadata) ... ok

----------------------------------------------------------------------
Ran 3 tests in 3.317s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_selected_render (test_selected_pipeline.SelectedPipeline.test_selected_render) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.773s

OK
SELECTED_PIPELINE frames=4 rendered=2 region=32x32 cached=1
```

Scope: targeted tests only; no full-suite or perceptual quality benchmark. Region comparison reduces comparison pixels, not decoder size. Cache miss budget is per invocation; previously completed clips remain available. Selected shot names match all occurrences. Main unchanged.
