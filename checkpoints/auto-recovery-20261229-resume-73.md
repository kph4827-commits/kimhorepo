# recovery development round 73
Base: f8cab4c53e2ab39a39992e53a7482635bf342bca1962662a2272663243920d48

Cache distinguishes smooth orbit and reuses precomputed key on snapshot materialization; cached first request stage-cache-key calls reduced from 2 to 1 by removal of redundant hash.
Changed: video_engine/render_job_cache.py, tests/test_orbit_easing_cache.py, integration_tests/test_packed_orbit_split.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_orbit_easing_cache test_orbit_cache_window test_verified_job_reuse

```
test_invalid (test_orbit_easing_cache.EasingCache.test_invalid) ... ok
test_key_and_reuse_hash (test_orbit_easing_cache.EasingCache.test_key_and_reuse_hash) ... ok
test_identity_and_forwarding (test_orbit_cache_window.OrbitCacheWindow.test_identity_and_forwarding) ... ok
test_invalid_phase (test_orbit_cache_window.OrbitCacheWindow.test_invalid_phase) ... ok
test_default_rechecks (test_verified_job_reuse.VerifiedJobReuse.test_default_rechecks) ... ok
test_reuse_and_budget (test_verified_job_reuse.VerifiedJobReuse.test_reuse_and_budget) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.005s

OK
```

Cross-branch actual Blender/FFmpeg integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests /usr/bin/python3 -m unittest -v test_packed_orbit_split
```
test_split_smooth_orbit (test_packed_orbit_split.PackedOrbitSplit.test_split_smooth_orbit) ... ok

----------------------------------------------------------------------
Ran 1 test in 7.987s

OK
PACKED_ORBIT_SPLIT clips=2 frames=4 seam_change=0.094987 prefix_frames=3 angles=-70.00..-93.33 -> -136.67..-160.00
```

Two 2-frame 64x64 clips actually rendered, verified, assembled 4 frames. Seam metric .094987 exceeds default .08; integration uses permissive 1.0 threshold solely to verify functional pipeline, not visual-quality pass. Prefix scan verifies no tail. Packed orbit input opt-in; smooth easing may have small motion near endpoints. Full regression, main merge, high-res/commercial quality/whole-system benchmark not run. Next: adaptive seam smoothing and test default threshold on a longer preview. No paid API.
