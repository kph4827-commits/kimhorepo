# Auto development 52 — quality

Base: 7986d3a5321a50a0ae650845a45a0555cfb394f581b91e72495a80b35b6c2c0a

Opt-in reusable signed RGB difference buffer in temporal accumulator, used by fused inspect_mp4; default returned arrays remain independent. 3 differences allocate 1 rather than 3 buffers, exact array/report parity.

Changes: video_engine/temporal_quality.py, video_engine/decoded_quality.py, tests/test_temporal_diff_buffer.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_temporal_diff_buffer test_shared_difference test_fused_inspection test_temporal_quality test_uint8_difference

```
test_reuse_is_opt_in_and_exact (test_temporal_diff_buffer.TemporalDiffBuffer.test_reuse_is_opt_in_and_exact) ... ok
test_one_abs_per_pair (test_shared_difference.SharedDifferenceTests.test_one_abs_per_pair) ... ok
test_equivalent_and_one_decode (test_fused_inspection.FusedInspectionTests.test_equivalent_and_one_decode) ... ok
test_all_cuts (test_temporal_quality.TemporalTests.test_all_cuts) ... ok
test_cut_static_motion (test_temporal_quality.TemporalTests.test_cut_static_motion) ... ok
test_invalid (test_temporal_quality.TemporalTests.test_invalid) ... ok
test_exact_unsigned_extremes (test_uint8_difference.Uint8DifferenceTests.test_exact_unsigned_extremes) ... ok
test_stored_frame_bytes (test_uint8_difference.Uint8DifferenceTests.test_stored_frame_bytes) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.100s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_cpu_denoise_pipeline

```
test_filtered_repeated_pose_and_frame_index (test_cpu_denoise_pipeline.CPUDenoisePipeline.test_filtered_repeated_pose_and_frame_index) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.641s

OK
CPU_MEDIAN 2 REUSED 2 FRAMES 4
5000 IK solves, 3 trials, median seconds: 0.11883496600012222 0.069811073999972 exact parity
```

Scope: targeted regressions and actual integration; not full suite. Benchmark IK only. Main unchanged. Next: Measure HD inspection memory under buffer pooling.
