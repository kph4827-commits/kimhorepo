# render development round 56 — 2026-12-29 KST

Base: da608134f16f31910b0ad79fbb262a33bac78555bd2ee2ad41754dcc4e9cd4b3

Optional Cycles adaptive sampling noise threshold with bounded input; defaults unchanged.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_adaptive_sampling test_encode_preset

```
test_invalid (test_adaptive_sampling.AdaptiveSampling.test_invalid) ... ok
test_real_render (test_adaptive_sampling.AdaptiveSampling.test_real_render) ... ok
test_encode (test_encode_preset.EncodePreset.test_encode) ... ok
test_invalid (test_encode_preset.EncodePreset.test_invalid) ... ok

----------------------------------------------------------------------
Ran 4 tests in 7.857s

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
