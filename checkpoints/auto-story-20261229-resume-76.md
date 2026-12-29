# story development round 76
Base: 2d7260223033bfd56a206a4929d7def284184ddd1b45f99b8f9621812927dcd7

Read-only render-job/raw RGB resource summary without allocating job dictionaries; separate job and RGB workload gates.
Changed: video_engine/story_scene_contract.py, tests/test_scene_render_budget.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_scene_render_budget test_orbit_requirements test_packed_orbit_phase

```
test_summary_no_jobs (test_scene_render_budget.SceneRenderBudget.test_summary_no_jobs) ... ok
test_invalid_gap (test_orbit_requirements.OrbitRequirements.test_invalid_gap) ... ok
test_report_without_retiming (test_orbit_requirements.OrbitRequirements.test_report_without_retiming) ... ok
test_invalid_policy (test_packed_orbit_phase.PackedOrbitPhase.test_invalid_policy) ... ok
test_phase_roundtrip (test_packed_orbit_phase.PackedOrbitPhase.test_phase_roundtrip) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.002s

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
