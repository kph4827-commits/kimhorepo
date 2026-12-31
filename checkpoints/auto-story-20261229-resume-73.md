# story development round 73
Base: 2accb87dd83e3759798d9cb66f73d529aab3e7ad871ef2bd1a55b7c4f3d0e36e

Scene contract emits continuous orbit offsets and total frame count; existing packed plan v1/v2 roundtrip preserves fields.
Changed: video_engine/story_scene_contract.py, tests/test_packed_orbit_phase.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_packed_orbit_phase test_packed_scene_plan test_indexed_scene_plan

```
test_invalid_policy (test_packed_orbit_phase.PackedOrbitPhase.test_invalid_policy) ... ok
test_phase_roundtrip (test_packed_orbit_phase.PackedOrbitPhase.test_phase_roundtrip) ... ok
test_roundtrip (test_packed_scene_plan.PackedPlanTests.test_roundtrip) ... ok
test_roundtrip_smaller (test_indexed_scene_plan.IndexedPlanTests.test_roundtrip_smaller) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.013s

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
