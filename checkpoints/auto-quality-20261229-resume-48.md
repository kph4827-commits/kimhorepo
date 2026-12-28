# Auto development 48 — quality

Base: 0a2baff5d67e052437a0a6b8423a03bd01e6cbe877b45ca25db84b4af0a60bfe

Identical luma arrays now return SSIM 1 without float64 conversion or contraction, and already-L images skip conversion. Add optional PSNR delivery threshold; exact/missing/low cases tested.

Changes: video_engine/structural_quality.py, tests/test_ssim_fast_identity_psnr.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_ssim_fast_identity_psnr test_block_contraction test_integer_comparison

```
test_identity_skips_contraction_and_conversion (test_ssim_fast_identity_psnr.IdentityPSNR.test_identity_skips_contraction_and_conversion) ... ok
test_optional_psnr_gate (test_ssim_fast_identity_psnr.IdentityPSNR.test_optional_psnr_gate) ... ok
test_identity (test_block_contraction.BlockContraction.test_identity) ... ok
test_partial_edges_match_scalar (test_block_contraction.BlockContraction.test_partial_edges_match_scalar) ... ok
test_extreme_error_exact (test_integer_comparison.IntegerComparison.test_extreme_error_exact) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.069s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_low_angle_pipeline

```
test_low_angle_cached_motion (test_low_angle_pipeline.LowAnglePipeline.test_low_angle_cached_motion) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.951s

OK
LOW_ANGLE low_angle CACHE_HIT True SSIM 1.0
```

Scope: targeted regressions and one actual integration; not full suite, no speed benchmark. Main unchanged. Next: Measure larger-frame identity comparison cost.
