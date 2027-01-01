# Auto development 47 — quality

Base: e72157ef058c2871b4a2978ae5f28273d6319d63d94911509d80d4c1d13e463c

Optional max_frames budget for exact frame comparison, with fail-closed overrun. Skip redundant RGB copies (2 -> 0 in two-frame test), keep exact RGBA/RGB comparison parity.

Changes: video_engine/decoded_quality.py, tests/test_comparison_budget_rgb.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_comparison_budget_rgb test_integer_comparison test_decoded_luminance

```
test_rgb_copy_removed_and_limit (test_comparison_budget_rgb.ComparisonBudget.test_rgb_copy_removed_and_limit) ... ok
test_extreme_error_exact (test_integer_comparison.IntegerComparison.test_extreme_error_exact) ... ok
test_real_h264 (test_decoded_luminance.DecodedLuminanceTests.test_real_h264) ... ok

----------------------------------------------------------------------
Ran 3 tests in 1.797s

OK
```

Representative cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_repeat_pose_pipeline

```
test_repeat_pose_output_parity (test_repeat_pose_pipeline.RepeatPosePipeline.test_repeat_pose_output_parity) ... ok

----------------------------------------------------------------------
Ran 1 test in 11.124s

OK
MOTION_INPUT_BYTES 553 465
PNG_DECODES [4, 2] LUMA_PARITY True
COPY_PROBES 2
PAIR_DIFFS [3, 1] STREAM_COPY True COPY_EXACT True
RENDER_COUNTS [4, 2] EXACT True SSIM 1.0 ASSEMBLED 8 INPUT_HASHES 2 PROBES_INCL_OUTPUT 2
```

Scope: targeted tests + representative integration, not full suite; no runtime speed benchmark. Main unchanged. Next: Benchmark full-size reference comparison memory.
