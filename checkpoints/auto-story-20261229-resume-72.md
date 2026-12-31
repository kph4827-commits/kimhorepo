# story development round 72
Base: cf5803d9ffb24f224160da05185e94f35331f40900b48e7ffdb4048469affb0c

Opt-in continuous orbit jobs carry full shot length and local offset without expanding per-frame records.
Changed: video_engine/storyboard.py, tests/test_continuous_orbit.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_continuous_orbit test_transition_boundaries test_camera_selection

```
test_override_and_invalid (test_continuous_orbit.ContinuousOrbit.test_override_and_invalid) ... ok
test_split_and_clipped (test_continuous_orbit.ContinuousOrbit.test_split_and_clipped) ... ok
test_half_open_and_clipping (test_transition_boundaries.TransitionBoundaries.test_half_open_and_clipping) ... ok
test_invalid_filter (test_transition_boundaries.TransitionBoundaries.test_invalid_filter) ... ok
test_combined_selection_and_override (test_camera_selection.CameraSelection.test_combined_selection_and_override) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.002s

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
