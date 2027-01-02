# render development round 71
Base: e11a86b007785c5084ba278399ee94d9c84079374011a0d70bb2f2a76da0cd47

Configurable signed orbit camera sweep (1–180 degrees); default retained.
Changed: video_engine/blender_smoke.py, tests/test_orbit_sweep.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_orbit_sweep.OrbitSweep.test_invalid_sweeps test_orbit_budget.OrbitBudget.test_early_guards test_render_geometry_plan

```
test_invalid_sweeps (test_orbit_sweep.OrbitSweep.test_invalid_sweeps) ... ok
test_early_guards (test_orbit_budget.OrbitBudget.test_early_guards) ... ok
test_no_blender_and_repeat_policy (test_render_geometry_plan.RenderGeometryPlan.test_no_blender_and_repeat_policy) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.008s

OK
```

Cross-branch actual Blender/FFmpeg integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests /usr/bin/python3 -m unittest -v test_bounded_preview_pipeline
```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 6.153s

OK
BOUNDED_PREVIEW frames=4 rendered=4 input_bytes=823 hits=1
```

Initial pytest unavailable; used unittest. Quality mock corrected to closable generator, reran successfully. Full regression, main merge, commercial quality, whole-system timings untested. Exact prefilter is opt-in and may add work on mostly nonidentical content. Verified snapshot is opt-in, requires immutable artifacts for duration of iterator. Reverse orbit actual integration used four 64x64 frames, no separate duplicate render. Next: carry orbit policy into scene job contract and verify cache identity, measure larger preview. No paid API.
