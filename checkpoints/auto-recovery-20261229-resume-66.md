# recovery round 66 — 2026-12-29 KST

Base: 0d99254df3044a1af9197bc3d5cbfb6d47923b7a823546bd167917cb3bd2db01

Reject oversized expanded batch before packed-motion expansion; optional job keys and unique missing key summary without extra hashes.

Focused tests (final exit 0): PYTHONPATH=.:tests python -m unittest -v test_cache_key_details test_packed_batch_limits test_missing_job_budget test_batch_cache_inspect

```
test_repeat_key_and_preflight (test_cache_key_details.CacheKeyDetails.test_repeat_key_and_preflight) ... ok
test_oversized_rejected_before_expansion (test_packed_batch_limits.PackedBatchLimitTests.test_oversized_rejected_before_expansion) ... ok
test_early_missing_gate (test_missing_job_budget.MissingJobBudget.test_early_missing_gate) ... ok
test_coverage (test_batch_cache_inspect.BatchCacheInspect.test_coverage) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.004s

OK
```
Initial test harness error: recovery-only source mirror lacks action module; use isolated mock dependency for early-rejection regression and real action in integration. Rerun passed.\n
Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.987s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured call counts, identical input and original GitHub code:
```
video_engine.base_decoded_quality region mean calls 8
video_engine.decoded_quality region mean calls 4
video_engine.base_storyboard job dicts 12 jobs reported 12
video_engine.storyboard job dicts 0 jobs reported 12
video_engine.base_arm_ik3d unsynchronized conversion joint checks 18
video_engine.arm_ik3d unsynchronized conversion joint checks 0
```

Remaining: full regression, main integration, high-resolution quality and end-to-end performance benchmark. Hardlink avoids copy only on supported same-filesystem paths; fallback copy preserved. Activity limits optional, not perceptual scoring. 64x64 CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
