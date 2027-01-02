# render development round 74
Base: d87d7be63d8937cf5885f99746921697eabe3409c974e12c5dcafa9718dcc5fa

Whole-shot angular-step bound (including clip seams) rejects excessive motion before renderer; reports conservative step bound.
Changed: video_engine/blender_smoke.py, tests/test_orbit_step_budget.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_orbit_step_budget test_orbit_easing test_orbit_window

```
test_full_shot_budget_before_render (test_orbit_step_budget.OrbitStepBudget.test_full_shot_budget_before_render) ... ok
test_smooth_preflight (test_orbit_easing.OrbitEasing.test_smooth_preflight) ... ok
test_validation (test_orbit_easing.OrbitEasing.test_validation) ... ok
test_valid_window_preflight (test_orbit_window.OrbitWindow.test_valid_window_preflight) ... ok
test_window_validation_without_blender (test_orbit_window.OrbitWindow.test_window_validation_without_blender) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.009s

OK
```

Cross-branch actual Blender/FFmpeg integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests /usr/bin/python3 -m unittest -v test_orbit_step_quality
```
test_bounded_smooth_orbit (test_orbit_step_quality.OrbitStepQuality.test_bounded_smooth_orbit) ... ok

----------------------------------------------------------------------
Ran 1 test in 7.649s

OK
ORBIT_STEP_QUALITY frames=8 seam=0.068019 default_pass=True step_bound=19.285714
```

Actual two 4-frame 64x64 clips, 8-frame assembled video, default seam limit .08 passed. Prior round's 4-frame different motion sample seam .094987, current .068019; different duration and motion, not controlled speed/quality comparison. Angular-step guard is conservative, adds cache identity setting; longer scenes require extra frames/render work. Exact prefilter opt-in; prefix inspection checks only requested boundaries. Full regression/main merge/high-resolution/commercial quality/whole-system timing not run. Next: plan per-job resource bounds and reuse compatible artifacts across guard settings; verify longer realistic previews. No paid API.
