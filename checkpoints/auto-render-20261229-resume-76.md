# render development round 76
Base: 944d99006046b0f19a1c1502b7f6128c98a8c816b768c42a3ef3a335e8120d93

Preview resource planner estimates raw RGB workload and caps decoded PNG LRU; rejects excess raw RGB budget before Blender.
Changed: video_engine/blender_smoke.py, tests/test_preview_resources.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_preview_resources test_orbit_camera_plan test_orbit_budget.OrbitBudget.test_early_guards

```
test_budget (test_preview_resources.PreviewResources.test_budget) ... ok
test_global_peak_and_split (test_orbit_camera_plan.OrbitCameraPlan.test_global_peak_and_split) ... ok
test_large_window_only_allocates_clip (test_orbit_camera_plan.OrbitCameraPlan.test_large_window_only_allocates_clip) ... ok
test_early_guards (test_orbit_budget.OrbitBudget.test_early_guards) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.002s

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
