# quality development round 56 — 2026-12-29 KST

Base: 1b18b6b315566c91ebfa0eb9e112aaf21ea6a4c6e948060ffe3806170732fb37

Explicit bad-frame fraction tolerance while retaining strict default and mean MAE gate.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_bad_frame_fraction test_compare_frame_gate test_compare_reduction_gate

```
test_allow_explicit_fraction (test_bad_frame_fraction.BadFrameFraction.test_allow_explicit_fraction) ... ok
test_single_buffer_and_worst_gate (test_compare_frame_gate.FrameGate.test_single_buffer_and_worst_gate) ... ok
test_extreme_and_gate (test_compare_reduction_gate.ComparisonGate.test_extreme_and_gate) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.012s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_adaptive_render_and_cache (test_adaptive_pipeline.AdaptivePipeline.test_adaptive_render_and_cache) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.626s

OK
ADAPTIVE_PIPELINE frames=4 rendered=2 noise_threshold=.2 cache_hit=True bad_frame_fraction=0
```

Scope: targeted tests only. No full-suite, subjective visual quality or adaptive savings benchmark; main unchanged. Next: compatible efficiency improvements and targeted regression checks.
