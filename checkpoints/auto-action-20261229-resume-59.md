# action development round 59 — 2026-12-29 KST

Base: e09a9bd611f47e16ba3df13d2b1f8a8b5473982f2ef0f04c22c350e771218593

Optional streaming vector acceleration diagnostics and gate, with no per-frame arrays.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_motion_acceleration test_packed_speed test_idle_motion_gate

```
test_vector_change (test_motion_acceleration.Acceleration.test_vector_change) ... ok
test_direct_equal (test_packed_speed.PackedSpeed.test_direct_equal) ... ok
test_consecutive_idle_pairs (test_idle_motion_gate.IdleGate.test_consecutive_idle_pairs) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.007s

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
