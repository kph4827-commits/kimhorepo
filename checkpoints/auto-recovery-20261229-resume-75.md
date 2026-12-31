# recovery development round 75
Base: 737bf7c83278e84e71641ade58cb169440741288171986a93609237e5149245b

Angular speed guard remains validated before cache lookup but excluded from image identity; valid guard changes share exact bytes. Two actual clip cache hits avoid rerendering.
Changed: video_engine/render_job_cache.py, tests/test_compatible_orbit_cache.py, integration_tests/test_orbit_step_quality.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_compatible_orbit_cache test_orbit_step_cache test_orbit_easing_cache

```
test_reuse_different_valid_guard (test_compatible_orbit_cache.CompatibleOrbitCache.test_reuse_different_valid_guard) ... ok
test_guard_and_forward (test_orbit_step_cache.OrbitStepCache.test_guard_and_forward) ... ok
test_invalid (test_orbit_easing_cache.EasingCache.test_invalid) ... ok
test_key_and_reuse_hash (test_orbit_easing_cache.EasingCache.test_key_and_reuse_hash) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.005s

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
