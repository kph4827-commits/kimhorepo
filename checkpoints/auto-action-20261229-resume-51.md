# Auto development 51 — action

Base: a57e60dcfedd318163a0165ebdedcba2b3077f029e30266970e66d93218838f6

Add opt-in minimum contact duration, retaining hysteresis and original default. Seven-frame test: filter 1-frame false contact; events 6 -> 4, final half-open interval preserved.

Changes: video_engine/arm_ik3d.py, tests/test_min_contact_frames.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_min_contact_frames test_contact_hysteresis test_bimanual_motion

```
test_filter_short_contacts_and_keep_final_range (test_min_contact_frames.MinContactFrames.test_filter_short_contacts_and_keep_final_range) ... ok
test_hysteresis_and_cached_distance (test_contact_hysteresis.ContactHysteresis.test_hysteresis_and_cached_distance) ... ok
test_invalid_release (test_contact_hysteresis.ContactHysteresis.test_invalid_release) ... ok
test_contact_window (test_bimanual_motion.BimanualTests.test_contact_window) ... ok
test_mismatch (test_bimanual_motion.BimanualTests.test_mismatch) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.009s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_low_angle_pipeline

```
test_low_angle_cached_motion (test_low_angle_pipeline.LowAnglePipeline.test_low_angle_cached_motion) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.951s

OK
LOW_ANGLE low_angle CACHE_HIT True SSIM 1.0
```

Scope: targeted regressions and one actual integration; not full suite, no speed benchmark. Main unchanged. Next: Add velocity-aware contact candidate scoring.
