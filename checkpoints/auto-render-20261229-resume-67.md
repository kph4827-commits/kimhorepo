# render round 67 — 2026-12-29 KST

Base: a4cf2dc988fe9dbd26eed2540450c24622fcee7b81039d786e0fd076c9477cea

Stream render geometry keys without intermediate primary/secondary lists; adjustable bounded CPU render and encoder threads, default 2.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_render_threads test_unique_geometry_budget test_geometry_validation_cache

```
test_preflight (test_render_threads.RenderThreads.test_preflight) ... ok
test_single_thread_render (test_render_threads.RenderThreads.test_single_thread_render) ... ok
test_budget_and_sparse (test_unique_geometry_budget.UniqueGeometryBudget.test_budget_and_sparse) ... ok
test_bone_validation_once (test_geometry_validation_cache.GeometryValidationCache.test_bone_validation_once) ... ok
test_invalid_duplicate_metadata (test_geometry_validation_cache.GeometryValidationCache.test_invalid_duplicate_metadata) ... ok

----------------------------------------------------------------------
Ran 5 tests in 6.166s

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
