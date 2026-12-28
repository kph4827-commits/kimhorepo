# quality development round 58 — 2026-12-29 KST

Base: b2ce423e5990e2554a3129db4391c7083c0656b24687e8b63f4a831b2f04332c

Optional aggregate PSNR threshold using existing metric; exact comparisons pass.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_psnr_gate test_bad_frame_run test_compare_frame_gate

```
test_gates (test_psnr_gate.PSNRGate.test_gates) ... ok
test_run_gate (test_bad_frame_run.BadFrameRun.test_run_gate) ... ok
test_single_buffer_and_worst_gate (test_compare_frame_gate.FrameGate.test_single_buffer_and_worst_gate) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.004s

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
