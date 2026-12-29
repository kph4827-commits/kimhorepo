# recovery development round 76
Base: c77204b511afcb9247e53f4717ff9446d988065183bc3fe27de0fb7fc7d865da

Batch and direct scene jobs use sparse packed pose expansion with absolute indices; 20 rows validated, 4 materialized, cache keys identical to expanded input.
Changed: video_engine/render_job_cache.py, tests/test_sparse_render_windows.py, integration_tests/test_orbit_step_quality.py.

Focused test command (exit 0): PYTHONPATH=.:tests:../run_2 /usr/bin/python3 -m unittest -v test_sparse_render_windows test_compatible_orbit_cache test_packed_batch_limits test_orbit_step_cache

```
test_keys_and_expansion_count (test_sparse_render_windows.SparseRenderWindows.test_keys_and_expansion_count) ... ok
test_reuse_different_valid_guard (test_compatible_orbit_cache.CompatibleOrbitCache.test_reuse_different_valid_guard) ... ok
test_oversized_rejected_before_expansion (test_packed_batch_limits.PackedBatchLimitTests.test_oversized_rejected_before_expansion) ... ok
test_guard_and_forward (test_orbit_step_cache.OrbitStepCache.test_guard_and_forward) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.007s

OK
```

Cross-branch actual Blender/FFmpeg integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests /usr/bin/python3 -m unittest -v test_orbit_step_quality
```
test_bounded_smooth_orbit (test_orbit_step_quality.OrbitStepQuality.test_bounded_smooth_orbit) ... ok

----------------------------------------------------------------------
Ran 1 test in 8.073s

OK
ORBIT_STEP_QUALITY frames=8 seam=0.068019 default_pass=True step_bound=19.285714 context_ratio=1.2883 second_render_count=0 packed_frames=24 rendered_frames=8
```

24 packed frames per arm, subset of 8 rendered, two 4-frame 64x64 clips; default seam .08 and opt-in context ratio <=2 passed. Each raw RGB workload estimate 49152 bytes, LRU capacity 24576 bytes (not process RAM or encoded file size). Sparse expansion retains O(total frames) row validation and slot list, not full pose dictionaries; this is not elapsed speed measurement. Recovery depends on new action helper; tested together across branches, not merged main. Full regression/high-res/commercial quality/whole-system timing not run. Next: resource policy in cache preflight, packed clip range support and larger preview. No paid API.
