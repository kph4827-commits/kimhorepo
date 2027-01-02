# render development round 72
Base: 9bdae7f9037b2e7559446f8a7b78213e13dcd1ab1c118ade82bb622c665151ec

Shot-local orbit frame window preserves camera trajectory across split renders; reports first/last angles, normal defaults unchanged.
Changed: video_engine/blender_smoke.py, tests/test_orbit_window.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_orbit_window test_orbit_sweep.OrbitSweep.test_invalid_sweeps test_orbit_budget.OrbitBudget.test_early_guards

```
test_valid_window_preflight (test_orbit_window.OrbitWindow.test_valid_window_preflight) ... ok
test_window_validation_without_blender (test_orbit_window.OrbitWindow.test_window_validation_without_blender) ... ok
test_invalid_sweeps (test_orbit_sweep.OrbitSweep.test_invalid_sweeps) ... ok
test_early_guards (test_orbit_budget.OrbitBudget.test_early_guards) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.005s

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
