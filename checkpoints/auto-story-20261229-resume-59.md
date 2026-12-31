# story development round 59 — 2026-12-29 KST

Base: e642eb7a8c5e1dd7b34f3cf8b2d77dae0c0680765859c4dcecb31f64d66636ad

Direct shot-to-render-cache job iterator with frame, job and FPS bounds; no per-frame expansion.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_direct_render_jobs test_batch_count_budget test_batch_minimum

```
test_jobs (test_direct_render_jobs.DirectRenderJobs.test_jobs) ... ok
test_preflight (test_batch_count_budget.BatchCountBudget.test_preflight) ... ok
test_tail_and_preflight (test_batch_minimum.BatchMinimum.test_tail_and_preflight) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.001s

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
