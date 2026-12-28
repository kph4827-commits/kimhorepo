# story development round 58 — 2026-12-29 KST

Base: 88d097cd21ca682ace597c150c8d829c2eaa45141574a119d9703833d70a14e7

Preflight optional batch count limit using shot spans without per-frame expansion.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_batch_count_budget test_batch_minimum test_frame_batches

```
test_preflight (test_batch_count_budget.BatchCountBudget.test_preflight) ... ok
test_tail_and_preflight (test_batch_minimum.BatchMinimum.test_tail_and_preflight) ... ok
test_split_exact (test_frame_batches.FrameBatches.test_split_exact) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.001s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_output_file_and_cache_gate (test_output_budget_pipeline.OutputBudgetPipeline.test_output_file_and_cache_gate) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.746s

OK
OUTPUT_BUDGET frames=4 rendered=2 bytes=2538 cache_hit=True over_budget_rejected=True
```

Scope: focused tests only; no full-suite, performance benchmark or subjective visual quality validation. PSNR self-reference tests verify gate mechanics, not perceived quality. Byte limit rejects oversized completed encodes, not a hard limit on encoder temporary storage. Main unchanged. Next: compatible efficiency improvements.
