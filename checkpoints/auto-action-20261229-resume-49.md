# Auto development 49 — action

Base: 8ae32352fa06ea04c4b5bd0e1e3db5a28ebb49a49429082be22bf2d24116eabe

Compute RMS block reductions in one vectorized operation instead of per-block Python calls. 80 blocks for 160 ms window -> 1 reduction; onset and decoded impact checks passed.

Changes: video_engine/duel_audio_sync.py, tests/test_vector_impact_rms.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_vector_impact_rms test_duel_audio_energy test_duel_audio_tail

```
test_one_reduction_for_all_blocks (test_vector_impact_rms.VectorImpactRMS.test_one_reduction_for_all_blocks) ... ok
test_bad_metadata (test_duel_audio_energy.ImpactEnergyTests.test_bad_metadata) ... ok
test_contrast (test_duel_audio_energy.ImpactEnergyTests.test_contrast) ... ok
test_decoded_close_original_impulses (test_duel_audio_tail.TailTests.test_decoded_close_original_impulses) ... ok
test_invalid_tail (test_duel_audio_tail.TailTests.test_invalid_tail) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.788s

OK
AUDIO_CLOSE_IMPACTS [(0.0, 7500.398134053429), (0.0, 1149.6366072614956)]
```

Scope: targeted regressions only; full suite not run. Main unchanged. Next: Benchmark RMS runtime on larger event sets.
