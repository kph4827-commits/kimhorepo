# Normalize preview resource limits before cache lookup

Base: 02ac55d0bdc2b7965612038bd972d94888b0bef04b671f0013a90329b9b62c2c

Changed video_engine/render_job_cache.py, tests/test_preview_resource_cache.py, integration_tests/test_orbit_step_quality.py.

Targeted unit tests: 3 passed.

```
test_guard_cache_reuse (test_preview_resource_cache.PreviewResourceCache.test_guard_cache_reuse) ... ok
test_defaults_and_resource_identity (test_resource_cache.ResourceCache.test_defaults_and_resource_identity) ... ok
test_guard_and_forward (test_orbit_step_cache.OrbitStepCache.test_guard_and_forward) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.011s

OK
```

Five-branch local integration: actual Blender/FFmpeg 8-frame 64x64 preview, two clips, seam 0.068019 (limit 0.08), context ratio 1.2883 (limit 2), compatible cache policy reused both clips, zero repeat rendering. Pixel-sample and decoded RGB budgets are estimates/payload accounting, not actual peak process RAM or GPU execution time. Full regression and production resolution not tested. Main branch unchanged.
