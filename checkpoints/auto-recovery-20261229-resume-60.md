# recovery development round 60 — 2026-12-29 KST

Base: 43bcdc0d136a09659d5504face0304bc85184d2308e6f56cd192d45305011ae6

Optional batch cache-miss count budget; existing hits remain reusable, stop before excess render.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_cache_miss_budget test_total_output_budget test_cache_only_mode

```
test_miss_count_and_resume (test_cache_miss_budget.CacheMissBudget.test_miss_count_and_resume) ... ok
test_limit_and_resume (test_total_output_budget.TotalOutputBudget.test_limit_and_resume) ... ok
test_cache_only_miss_does_not_create_or_render (test_cache_only_mode.CacheOnlyMode.test_cache_only_miss_does_not_create_or_render) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.012s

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
