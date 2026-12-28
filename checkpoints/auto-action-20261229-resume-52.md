# Auto development 52 — action

Base: 68e50ce7ca56160f5fe106068cab2a617961d520a4c70e694d1306a05440e7d4

Optional contact onset approach speed in coordinate units/sec. First sample lacks velocity evidence; release hysteresis unchanged. Example suppress slow candidate; events 4 -> 2. No physics impact force claim.

Changes: video_engine/arm_ik3d.py, tests/test_contact_approach_speed.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_contact_approach_speed test_min_contact_frames test_contact_hysteresis

```
test_initial_contact_has_no_velocity_evidence (test_contact_approach_speed.ContactApproachSpeed.test_initial_contact_has_no_velocity_evidence) ... ok
test_slow_entry_rejected_fast_entry_kept (test_contact_approach_speed.ContactApproachSpeed.test_slow_entry_rejected_fast_entry_kept) ... ok
test_filter_short_contacts_and_keep_final_range (test_min_contact_frames.MinContactFrames.test_filter_short_contacts_and_keep_final_range) ... ok
test_hysteresis_and_cached_distance (test_contact_hysteresis.ContactHysteresis.test_hysteresis_and_cached_distance) ... ok
test_invalid_release (test_contact_hysteresis.ContactHysteresis.test_invalid_release) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.007s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_duel_tracking_pipeline

```
test_bimanual_story_render_and_seam (test_duel_tracking_pipeline.DuelTrackingPipeline.test_bimanual_story_render_and_seam) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.566s

OK
DUEL_TRACKING {'frames': 2, 'passed': True, 'seams': [{'frame': 1, 'change': 0.0654778773488562, 'passed': True}]}
500 shots, 10000 identical queries, 3 trials, median seconds: 0.15840616299988142 0.012389046999942366
```

Scope: targeted regressions and one actual integration; not whole suite. Benchmark is lookup only, not rendering speed. Main unchanged. Next: Test velocity thresholds with longer original motion.
