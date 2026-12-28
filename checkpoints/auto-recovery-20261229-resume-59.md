# recovery development round 59 — 2026-12-29 KST

Base: b2210c0ed496e1ea03446aa43b16c0ced7dde290713f6462bfdbc815f8c0dee6

Optional cumulative output byte budget counts verified clip bytes, allows resume and avoids duplicate cache identity.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_total_output_budget test_output_budget_cache test_cache_only_mode

```
test_limit_and_resume (test_total_output_budget.TotalOutputBudget.test_limit_and_resume) ... ok
test_reject_and_same_key (test_output_budget_cache.OutputBudgetCache.test_reject_and_same_key) ... ok
test_cache_only_miss_does_not_create_or_render (test_cache_only_mode.CacheOnlyMode.test_cache_only_miss_does_not_create_or_render) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.005s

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
