# story development round 75
Base: 8b2e2b8ff430876db96054a6b3d08000c4ce3f55fe29736d71893d49422496a8

Read-only per-scene orbit deficit report, recommended frame count and seconds without expanding jobs or silently changing timing.
Changed: video_engine/story_scene_contract.py, tests/test_orbit_requirements.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_orbit_requirements test_recommend_orbit_frames test_packed_orbit_phase

```
test_invalid_gap (test_orbit_requirements.OrbitRequirements.test_invalid_gap) ... ok
test_report_without_retiming (test_orbit_requirements.OrbitRequirements.test_report_without_retiming) ... ok
test_conservative_bounds (test_recommend_orbit_frames.OrbitFrameRecommendation.test_conservative_bounds) ... ok
test_invalid (test_recommend_orbit_frames.OrbitFrameRecommendation.test_invalid) ... ok
test_invalid_policy (test_packed_orbit_phase.PackedOrbitPhase.test_invalid_policy) ... ok
test_phase_roundtrip (test_packed_orbit_phase.PackedOrbitPhase.test_phase_roundtrip) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.010s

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
