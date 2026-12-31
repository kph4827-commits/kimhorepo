# action round 71 — 2026-12-29 KST

Base: ed8bcd3607f4d4cdcf8fb3c8fd03f86136faf6e6f1195f6dd30f1fc760882f82

Directional ease-in/ease-out options; stream world-space moving shoulder poses and avoid revalidating parsed targets or constructing local JSON rows.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_motion_ease_world test_moving_shoulder test_streamed_moving_origins test_linear_motion_easing test_timed_arm_motion

```
test_directional_easing_and_stream (test_motion_ease_world.MotionEaseWorld.test_directional_easing_and_stream) ... ok
test_invalid_start (test_moving_shoulder.MovingShoulderTests.test_invalid_start) ... ok
test_world_translation (test_moving_shoulder.MovingShoulderTests.test_world_translation) ... ok
test_endpoints_and_length (test_streamed_moving_origins.StreamOriginTests.test_endpoints_and_length) ... ok
test_linear_vs_smooth_and_endpoint (test_linear_motion_easing.LinearEasing.test_linear_vs_smooth_and_endpoint) ... ok
test_moving_shoulder_uses_same_easing (test_linear_motion_easing.LinearEasing.test_moving_shoulder_uses_same_easing) ... ok
test_bad_order (test_timed_arm_motion.TimedMotionTests.test_bad_order) ... ok
test_unequal_segments (test_timed_arm_motion.TimedMotionTests.test_unequal_segments) ... ok

----------------------------------------------------------------------
Ran 8 tests in 0.005s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.455s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_arm_ik3d vector validations 8
video_engine.arm_ik3d vector validations 5
video_engine.base_decoded_quality ROI boundary calculations 12
video_engine.decoded_quality ROI boundary calculations 4
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. PNG LRU tradeoff: 3 cached frames instead of 2 reduces repeated decoding on 3-way alternating sample, increases memory cap; defaults unchanged. Camera filter refers to authored camera, override changes output only. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
