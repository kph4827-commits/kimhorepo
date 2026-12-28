# Auto development 53 — action

Base: 44d6fca84e093cb2b8687e5e447aa525d51aec953b673beef1a608cc81b8e788

Timed IK and moving shoulders support linear vs default smoothstep easing; linear avoids smoothstep arithmetic, matching endpoints and stationary fast path. Exact intermediate target and world shoulder samples verified.

Changes: video_engine/arm_ik3d.py, tests/test_linear_motion_easing.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_linear_motion_easing test_timed_arm_motion test_timed_target_reuse test_moving_shoulder; extra test_packed_motion test_bimanual_motion test_contact_approach_speed test_min_contact_frames

```
test_linear_vs_smooth_and_endpoint (test_linear_motion_easing.LinearEasing.test_linear_vs_smooth_and_endpoint) ... ok
test_moving_shoulder_uses_same_easing (test_linear_motion_easing.LinearEasing.test_moving_shoulder_uses_same_easing) ... ok
test_bad_order (test_timed_arm_motion.TimedMotionTests.test_bad_order) ... ok
test_unequal_segments (test_timed_arm_motion.TimedMotionTests.test_unequal_segments) ... ok
test_timed_and_moving_holds (test_timed_target_reuse.TimedReuse.test_timed_and_moving_holds) ... ok
test_invalid_start (test_moving_shoulder.MovingShoulderTests.test_invalid_start) ... ok
test_world_translation (test_moving_shoulder.MovingShoulderTests.test_world_translation) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.007s

OK
test_invalid_row (test_packed_motion.PackedMotionTests.test_invalid_row) ... ok
test_lossless_bimanual (test_packed_motion.PackedMotionTests.test_lossless_bimanual) ... ok
test_contact_window (test_bimanual_motion.BimanualTests.test_contact_window) ... ok
test_mismatch (test_bimanual_motion.BimanualTests.test_mismatch) ... ok
test_initial_contact_has_no_velocity_evidence (test_contact_approach_speed.ContactApproachSpeed.test_initial_contact_has_no_velocity_evidence) ... ok
test_slow_entry_rejected_fast_entry_kept (test_contact_approach_speed.ContactApproachSpeed.test_slow_entry_rejected_fast_entry_kept) ... ok
test_filter_short_contacts_and_keep_final_range (test_min_contact_frames.MinContactFrames.test_filter_short_contacts_and_keep_final_range) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.007s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_high_angle_cache_only_pipeline

```
test_linear_high_angle_cache_hit_and_timed_quality (test_high_angle_cache_only_pipeline.HighAngleCacheOnlyPipeline.test_linear_high_angle_cache_hit_and_timed_quality) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.765s

OK
HIGH_ANGLE_CACHED True MEAN_MAE 0.0
500 shots, 10000 ordered queries, 5 trials, median seconds: 0.04234167399999933 0.007755204999966736
```

Scope: targeted and selected expanded regression tests plus actual integration; not full suite. Benchmark only timeline lookup. Main unchanged. Next: Add bounded easing profiles and benchmark.
