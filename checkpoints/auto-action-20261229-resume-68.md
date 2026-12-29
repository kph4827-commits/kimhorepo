# action round 68 — 2026-12-29 KST

Base: 81c26dfaa24839c83da8617e192d146f9bfda852982f016105daa20c5c81480f

Reject unsynchronized arms before joint scans; optional contact start/end event count cap.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_contact_event_budget test_min_contact_frames test_contact_approach_speed test_contact_hysteresis

```
test_event_budget (test_contact_event_budget.ContactEventBudget.test_event_budget) ... ok
test_sync_fails_before_pose_scan (test_contact_event_budget.ContactEventBudget.test_sync_fails_before_pose_scan) ... ok
test_filter_short_contacts_and_keep_final_range (test_min_contact_frames.MinContactFrames.test_filter_short_contacts_and_keep_final_range) ... ok
test_initial_contact_has_no_velocity_evidence (test_contact_approach_speed.ContactApproachSpeed.test_initial_contact_has_no_velocity_evidence) ... ok
test_slow_entry_rejected_fast_entry_kept (test_contact_approach_speed.ContactApproachSpeed.test_slow_entry_rejected_fast_entry_kept) ... ok
test_hysteresis_and_cached_distance (test_contact_hysteresis.ContactHysteresis.test_hysteresis_and_cached_distance) ... ok
test_invalid_release (test_contact_hysteresis.ContactHysteresis.test_invalid_release) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.006s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.149s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Actual baseline/current call counts with identical input and original GitHub code:
```
video_engine.base_storyboard tail boundary reads 512
video_engine.storyboard tail boundary reads 10
video_engine.base_blender_smoke RGB conversion calls 2
video_engine.blender_smoke RGB conversion calls 0
video_engine.base_arm_ik3d unsynchronized joint checks 27
video_engine.arm_ik3d unsynchronized joint checks 0
```

Remaining: full regression, branch integration, high-resolution quality and end-to-end performance. PNG budget is checked after render, during inspection; it does not prevent render-time disk use. Timed tolerance is opt-in; mean/gap/coverage policies remain. 64x64 CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
