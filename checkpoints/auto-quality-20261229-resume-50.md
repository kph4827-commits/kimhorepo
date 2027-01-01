# Auto development 50 — quality

Base: c65fb29735d1b8192732a27b9ba8b45bd7fe0c9b0eece655f26f5a53bfed650b

Timed comparison adds optional aggregate mean MAE gate and avoids unnecessary reference RGB conversion. Two frames with mean 15 reject budget 14 despite all passing individual frame threshold 20.

Changes: video_engine/decoded_quality.py, tests/test_timed_mean_mae.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_timed_mean_mae test_integer_comparison test_fused_inspection test_sparse_seam_conversion; extra test_block_contraction test_ssim_fast_identity_psnr test_region_rgb_reuse

```
test_mean_gate_and_rgb_no_conversion (test_timed_mean_mae.TimedMeanMAE.test_mean_gate_and_rgb_no_conversion) ... ok
test_extreme_error_exact (test_integer_comparison.IntegerComparison.test_extreme_error_exact) ... ok
test_equivalent_and_one_decode (test_fused_inspection.FusedInspectionTests.test_equivalent_and_one_decode) ... ok
test_only_adjacent_frames_converted (test_sparse_seam_conversion.SparseSeams.test_only_adjacent_frames_converted) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.011s

OK
test_identity (test_block_contraction.BlockContraction.test_identity) ... ok
test_partial_edges_match_scalar (test_block_contraction.BlockContraction.test_partial_edges_match_scalar) ... ok
test_identity_skips_contraction_and_conversion (test_ssim_fast_identity_psnr.IdentityPSNR.test_identity_skips_contraction_and_conversion) ... ok
test_optional_psnr_gate (test_ssim_fast_identity_psnr.IdentityPSNR.test_optional_psnr_gate) ... ok
test_rgb_skips_conversion_rgba_preserves_results (test_region_rgb_reuse.RGBRegionReuse.test_rgb_skips_conversion_rgba_preserves_results) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.041s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_high_angle_cache_only_pipeline

```
test_linear_high_angle_cache_hit_and_timed_quality (test_high_angle_cache_only_pipeline.HighAngleCacheOnlyPipeline.test_linear_high_angle_cache_hit_and_timed_quality) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.765s

OK
HIGH_ANGLE_CACHED True MEAN_MAE 0.0
500 shots, 10000 ordered queries, 5 trials, median seconds: 0.04234167399999933 0.007755204999966736
```

Scope: targeted and selected expanded regression tests plus actual integration; not full suite. Benchmark only timeline lookup. Main unchanged. Next: Evaluate aggregate error on longer sample.
