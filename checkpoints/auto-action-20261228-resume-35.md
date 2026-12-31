# Run 35 — action

Base: b03810557fb1380b0010bed30a86854b0564d7dfc37694b1b6d7c262f798a872

Implemented: Moving shoulder world coordinates with eased trajectory and shoulder-relative IK hand targets.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_moving_shoulder test_timed_arm_motion; exit 0, 4 passed, 0 failed/skipped in selected tests, 0.002s. Other unchanged tests not run. Overlay integration python -m unittest -v test_cached_directed_render: 1 passed in 5.045s, real tracking+dramatic 160x96 H264 6 frames at 24fps; 6071 bytes; 5/5 region pairs active. Actual render/cache miss 3.9791s, repeat verified cache hit 0.000160s; renderer called once. Temporary media removed, no audio. No full merged regression, main/mobile changes or paid API. Next: production integration, longer scenes and further cinematic quality.
