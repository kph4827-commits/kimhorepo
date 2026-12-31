# recovery development round 74
Base: c8c8b863b2be15125853c44000849193f62a6743fd152045f51d484891d355f2

Propagate angular-step guard to render preparation and dry-run cache plan; reject excessive motion before cache access; guard participates in cache identity.
Changed: video_engine/render_job_cache.py, tests/test_orbit_step_cache.py, integration_tests/test_orbit_step_quality.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_orbit_step_cache test_orbit_easing_cache test_orbit_cache_window

```
test_guard_and_forward (test_orbit_step_cache.OrbitStepCache.test_guard_and_forward) ... ok
test_invalid (test_orbit_easing_cache.EasingCache.test_invalid) ... ok
test_key_and_reuse_hash (test_orbit_easing_cache.EasingCache.test_key_and_reuse_hash) ... ok
test_identity_and_forwarding (test_orbit_cache_window.OrbitCacheWindow.test_identity_and_forwarding) ... ok
test_invalid_phase (test_orbit_cache_window.OrbitCacheWindow.test_invalid_phase) ... ok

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
