# recovery round 69 — 2026-12-29 KST

Base: a44b12efc9b2c79ba2c38a9f400ff04f3c35e6c477c48680543242e57c7de4e4

Optional snapshot reuse of verified matching cache keys within one read-only inspection; default still verifies each request and output budget counted per job.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_verified_snapshot test_early_cache_bytes test_cached_bytes_budget test_cache_key_details

```
test_repeat_and_budget (test_verified_snapshot.VerifiedSnapshot.test_repeat_and_budget) ... ok
test_budget_before_hash_and_unique_missing (test_early_cache_bytes.EarlyCacheBytes.test_budget_before_hash_and_unique_missing) ... ok
test_budget_and_single_key (test_cached_bytes_budget.CachedBytesBudget.test_budget_and_single_key) ... ok
test_repeat_key_and_preflight (test_cache_key_details.CacheKeyDetails.test_repeat_key_and_preflight) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.073s

OK
VERIFICATION_CALLS default=3 snapshot=1
MISS_CACHE_KEYS before=4 after=2
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.893s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_storyboard boundary reads 526
video_engine.storyboard boundary reads 26
video_engine.base_blender_smoke PNG decodes cache2 9
video_engine.blender_smoke PNG decodes cache2 4
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. Verified cache snapshot reuse is opt-in; repeated requested bytes still count, and default re-verification preserved. PNG reuse trusts stat identity in the private render directory. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
