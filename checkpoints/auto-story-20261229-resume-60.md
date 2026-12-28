# story development round 60 — 2026-12-29 KST

Base: 4dcddc0f5366bbd97a266be604eebf0bba56a54083e684bc29213eddd9af4bda

Optional shot-name selection applied before job-count and batch-size preflight.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_selected_render_jobs test_direct_render_jobs test_batch_count_budget

```
test_filter_before_budget (test_selected_render_jobs.SelectedRenderJobs.test_filter_before_budget) ... ok
test_jobs (test_direct_render_jobs.DirectRenderJobs.test_jobs) ... ok
test_preflight (test_batch_count_budget.BatchCountBudget.test_preflight) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.001s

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
