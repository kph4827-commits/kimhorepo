# story development round 74
Base: e91dcaaea7a19b399ede75bd012ba0d58d8ebbc8203b4ccc4f20c572b9151f6d

O(1) conservative orbit frame recommendation without changing authored timing; 90-degree smooth sweep / 20 deg bound -> 8 frames.
Changed: video_engine/story_scene_contract.py, tests/test_recommend_orbit_frames.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_recommend_orbit_frames test_packed_orbit_phase test_packed_scene_plan

```
test_conservative_bounds (test_recommend_orbit_frames.OrbitFrameRecommendation.test_conservative_bounds) ... ok
test_invalid (test_recommend_orbit_frames.OrbitFrameRecommendation.test_invalid) ... ok
test_invalid_policy (test_packed_orbit_phase.PackedOrbitPhase.test_invalid_policy) ... ok
test_phase_roundtrip (test_packed_orbit_phase.PackedOrbitPhase.test_phase_roundtrip) ... ok
test_roundtrip (test_packed_scene_plan.PackedPlanTests.test_roundtrip) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.031s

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
