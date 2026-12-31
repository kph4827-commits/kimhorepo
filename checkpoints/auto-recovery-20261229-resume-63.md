# recovery development round 63 — 2026-12-29 KST

Base: 201071aa256d9a695417b483dae1d0232d6a9d17911ef5b3eb5eff944caded63

Shared batch preflight for cache inspection and materialization; inspection supports total frame budget.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_shared_batch_preflight test_batch_cache_inspect test_total_output_budget

```
test_common_budget (test_shared_batch_preflight.SharedBatchPreflight.test_common_budget) ... ok
test_coverage (test_batch_cache_inspect.BatchCacheInspect.test_coverage) ... ok
test_limit_and_resume (test_total_output_budget.TotalOutputBudget.test_limit_and_resume) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.004s

OK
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
