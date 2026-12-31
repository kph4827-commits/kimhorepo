# action round 72 — 2026-12-29 KST

Base: 83bb4391eaeee6d1af3a41435bcf132f4fd101bfd5d3b53fb185697829c9f7fe

Per-segment ease choices and frame budget for timed/moving arm motion, avoid stationary vector arithmetic.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_segment_easing test_motion_ease_world test_moving_shoulder test_timed_arm_motion test_timed_target_reuse

```
test_mixed_ease_and_budget (test_segment_easing.SegmentEasing.test_mixed_ease_and_budget) ... ok
test_stationary (test_segment_easing.SegmentEasing.test_stationary) ... ok
test_directional_easing_and_stream (test_motion_ease_world.MotionEaseWorld.test_directional_easing_and_stream) ... ok
test_invalid_start (test_moving_shoulder.MovingShoulderTests.test_invalid_start) ... ok
test_world_translation (test_moving_shoulder.MovingShoulderTests.test_world_translation) ... ok
test_bad_order (test_timed_arm_motion.TimedMotionTests.test_bad_order) ... ok
test_unequal_segments (test_timed_arm_motion.TimedMotionTests.test_unequal_segments) ... ok
test_timed_and_moving_holds (test_timed_target_reuse.TimedReuse.test_timed_and_moving_holds) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.008s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.893s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_storyboard boundary reads 526
video_engine.storyboard boundary reads 26
video_engine.base_blender_smoke PNG decodes cache2 9
video_engine.blender_smoke PNG decodes cache2 4
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. Verified cache snapshot reuse is opt-in; repeated requested bytes still count, and default re-verification preserved. PNG reuse trusts stat identity in the private render directory. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
