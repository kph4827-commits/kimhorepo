# quality development round 57 — 2026-12-29 KST

Base: c88986d64fad44a730f28d2dfccd96422bf355eb206edf54265bdcf62d68fef7

Consecutive bad frame gate with explicit fraction policy; stream counters, strict default preserved.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_bad_frame_run test_bad_frame_fraction test_compare_frame_gate

```
test_run_gate (test_bad_frame_run.BadFrameRun.test_run_gate) ... ok
test_allow_explicit_fraction (test_bad_frame_fraction.BadFrameFraction.test_allow_explicit_fraction) ... ok
test_single_buffer_and_worst_gate (test_compare_frame_gate.FrameGate.test_single_buffer_and_worst_gate) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.007s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_batch_render_and_cache (test_bounce_pipeline.BouncePipeline.test_batch_render_and_cache) ... ok

----------------------------------------------------------------------
Ran 1 test in 7.023s

OK
BOUNCE_PIPELINE frames=5 batches=3+2 rendered=4 cache_hits=2 bad_run=0
```

Scope: focused tests; no full-suite, subjective visual quality or bounce performance benchmark. Decoded self-reference tests verify comparison mechanics, not perceptual quality. Main unchanged. Next: continue compatible efficiency improvements.
