# render development round 73
Base: b178cfb7cc407d6145cf34a4586554771b5c96f8b98f424de984c0dae77a3b4b

Smoothstep orbit easing, global phase retained across clips; precomputed camera angles shared by script/report.
Changed: video_engine/blender_smoke.py, tests/test_orbit_easing.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_orbit_easing test_orbit_window

```
test_smooth_preflight (test_orbit_easing.OrbitEasing.test_smooth_preflight) ... ok
test_validation (test_orbit_easing.OrbitEasing.test_validation) ... ok
test_valid_window_preflight (test_orbit_window.OrbitWindow.test_valid_window_preflight) ... ok
test_window_validation_without_blender (test_orbit_window.OrbitWindow.test_window_validation_without_blender) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.002s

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
