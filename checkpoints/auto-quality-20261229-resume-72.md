# quality development round 72
Base: 71921b45db74e91611036ba54fbb9b5b1b3f156327356992e797deae257074c0

Extend opt-in exact RGB prefilter to timed comparison; measured 4 -> 1 RGB difference calls and identical full report.
Changed: video_engine/decoded_quality.py, tests/test_timed_exact_prefilter.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_timed_exact_prefilter test_timed_mean_mae test_exact_prefilter

```
test_compare_preserves_timing_and_error (test_timed_exact_prefilter.TimedExactPrefilter.test_compare_preserves_timing_and_error) ... ok
test_invalid_policy (test_timed_exact_prefilter.TimedExactPrefilter.test_invalid_policy) ... ok
test_mean_gate_and_rgb_no_conversion (test_timed_mean_mae.TimedMeanMAE.test_mean_gate_and_rgb_no_conversion) ... ok
test_invalid_policy (test_exact_prefilter.ExactPrefilter.test_invalid_policy) ... ok
test_output_and_calls (test_exact_prefilter.ExactPrefilter.test_output_and_calls) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.011s

OK
```

Cross-branch actual Blender/FFmpeg integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests /usr/bin/python3 -m unittest -v test_bounded_preview_pipeline
```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 6.843s

OK
BOUNDED_PREVIEW frames=4 rendered=4 input_bytes=823 hits=1
```

Actual 4-frame subset of 8-frame orbit with offset 2, verified reported start angle -70-90*2/7 and cache hit. Other split windows checked via unit tests only, not a full stitched movie. Prefilter opt-in; mostly different frames can add work. Continuous orbit opt-in on FrameTimeline job generator, not yet legacy packed scene-plan serialization; tiny per-frame motion can trip existing motion change guard. Reverse canonical single-arm only, no contact events. Full regression/main integration/high resolution/perceptual quality/whole-system timing not run. Next: packed scene contract phase preservation and short seam validation across two clips. No paid API.
