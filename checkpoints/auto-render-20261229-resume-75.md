# render development round 75
Base: 6c6934ffe95751fb38fbedce797b5ed6ed1fe5690a52dfe61a159920b53d2629

Extract reusable orbit camera plan; at most clip-size angles for 100000-frame shot and O(1) exact smoothstep peak interval diagnostics.
Changed: video_engine/blender_smoke.py, tests/test_orbit_camera_plan.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_orbit_camera_plan test_orbit_step_budget test_orbit_window

```
test_global_peak_and_split (test_orbit_camera_plan.OrbitCameraPlan.test_global_peak_and_split) ... ok
test_large_window_only_allocates_clip (test_orbit_camera_plan.OrbitCameraPlan.test_large_window_only_allocates_clip) ... ok
test_full_shot_budget_before_render (test_orbit_step_budget.OrbitStepBudget.test_full_shot_budget_before_render) ... ok
test_valid_window_preflight (test_orbit_window.OrbitWindow.test_valid_window_preflight) ... ok
test_window_validation_without_blender (test_orbit_window.OrbitWindow.test_window_validation_without_blender) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.005s

OK
```

Cross-branch actual Blender/FFmpeg integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests /usr/bin/python3 -m unittest -v test_orbit_step_quality
```
test_bounded_smooth_orbit (test_orbit_step_quality.OrbitStepQuality.test_bounded_smooth_orbit) ... ok

----------------------------------------------------------------------
Ran 1 test in 8.258s

OK
ORBIT_STEP_QUALITY frames=8 seam=0.068019 default_pass=True step_bound=19.285714 context_ratio=1.2883 second_render_count=0
```

Actual two 4-frame 64x64 clips under 20-deg guard; second cache-only request with 25-deg guard has 2 hits and zero new renders. Default seam .08 passes, same .068019 as prior same input. Context ratio descriptive only, not pass gate. Cache guard treated as nonvisual even for custom render callbacks; callbacks must honor semantics. Older guard-keyed entries may be missed once; no migration. Repeated cycle output still requires independent list copies. Full regression/main merge/high-resolution/commercial quality/whole-system timing not run. Next: configurable preview resource profiles and packed pose slicing while preserving validation. No paid API.
