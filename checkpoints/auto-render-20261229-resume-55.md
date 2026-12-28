# render development round 55 — 2026-12-29 KST

Base: 24f27285aad609e395de95f7b7b7799e6edbce330ed1447d13b8b9a431c090f7

Optional x264 encoding preset, validated and reported; default unchanged.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_encode_preset test_encode_crf

```
test_encode (test_encode_preset.EncodePreset.test_encode) ... ok
test_invalid (test_encode_preset.EncodePreset.test_invalid) ... ok
test_real_encode (test_encode_crf.EncodeCRF.test_real_encode) ... ok
test_validation_and_zero_filter (test_encode_crf.EncodeCRF.test_validation_and_zero_filter) ... ok

----------------------------------------------------------------------
Ran 4 tests in 6.093s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_packed_render_and_cache (test_preset_pipeline.PresetPipeline.test_packed_render_and_cache) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.773s

OK
PRESET_PIPELINE frames=4 rendered=2 preset=veryfast cache_hit=True mean_timing_error_ms=0
```

Scope: targeted tests only; no full-suite or subjective visual comparison; no benchmark of preset speed. Main unchanged. Next: compatible efficiency improvements and targeted regression checks.
