# quality development round 74
Base: 7b2d39fb8a5a3f36a9550306555be8ffc84cb1071a4e5ad7de336551b0594e7f

Optional exact seam prefilter avoids 3 of 4 RGB difference calls with unchanged seam measurements; adds worst seam and fail count summary.
Changed: video_engine/decoded_quality.py, tests/test_seam_summary.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_seam_summary test_seam_prefix test_sparse_seam_conversion

```
test_invalid_setting (test_seam_summary.SeamSummary.test_invalid_setting) ... ok
test_summary_and_exact_skip (test_seam_summary.SeamSummary.test_summary_and_exact_skip) ... ok
test_early_stop_and_close (test_seam_prefix.SeamPrefix.test_early_stop_and_close) ... ok
test_invalid_empty (test_seam_prefix.SeamPrefix.test_invalid_empty) ... ok
test_only_adjacent_frames_converted (test_sparse_seam_conversion.SparseSeams.test_only_adjacent_frames_converted) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.013s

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
