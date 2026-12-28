# recovery development round 58 — 2026-12-29 KST

Base: 7956585d48f4a5ea01289fe0c05624f3e14ba26784bd5fc7c1798a1689269042

Enforce byte budget before artifact hashing or publication; runtime policy does not change cache identity.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_output_budget_cache test_bounce_cache test_cache_only_mode

```
test_reject_and_same_key (test_output_budget_cache.OutputBudgetCache.test_reject_and_same_key) ... ok
test_separate_cache (test_bounce_cache.BounceCache.test_separate_cache) ... ok
test_cache_only_miss_does_not_create_or_render (test_cache_only_mode.CacheOnlyMode.test_cache_only_miss_does_not_create_or_render) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.006s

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
