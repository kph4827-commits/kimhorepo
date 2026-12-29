# quality development round 76
Base: 932f09db184406d9bf535462d5535bfc952901bafb7b82414a6b7838fcdbda6f

Optional contextual seam ratio gate independent of absolute threshold; preflight rejects impossible frame budget without probing file.
Changed: video_engine/decoded_quality.py, tests/test_seam_context_gate.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_seam_context_gate test_seam_context test_seam_summary

```
test_budget_preflight (test_seam_context_gate.ContextGate.test_budget_preflight) ... ok
test_ratio_gate_and_absolute (test_seam_context_gate.ContextGate.test_ratio_gate_and_absolute) ... ok
test_shared_context (test_seam_context.SeamContext.test_shared_context) ... ok
test_tail_context_and_policy (test_seam_context.SeamContext.test_tail_context_and_policy) ... ok
test_invalid_setting (test_seam_summary.SeamSummary.test_invalid_setting) ... ok
test_summary_and_exact_skip (test_seam_summary.SeamSummary.test_summary_and_exact_skip) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.009s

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
