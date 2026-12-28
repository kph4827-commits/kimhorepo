# Auto development run 46 — action (2026-12-29 KST, manual)

Base: 218ae2fd7f2cb4aff5cec57ce3a824de50a60053c1fc431ad12501b1d4b4bcab
Main: 09b0f597952099d51e2db293f6beeb403161e4435ecb0b619fc801ca0f000a63
Issue #6 / PR #11. Compared all eight other remote branches against main; no overlapping changed path for this patch. Uncommitted PC/mobile work unknown.

Implemented: unify eased segment sampling for uniform, timed, and moving-shoulder motion. Stationary segments reuse the same immutable interpolated vector instead of recomputing each frame. Frame counts, endpoints, independent public pose lists and v1 contract unchanged.

Tests (exit 0, no failures/skips):
- `PYTHONPATH=tests:. python -m unittest -v test_eased_segment_reuse test_static_target_reuse test_timed_target_reuse test_timed_arm_motion test_streamed_moving_origins test_motion_optimized`: 10 passed, 0.024s.
- `PYTHONPATH=tests:. python -m unittest -v test_arm_ik3d test_arm_motion_contract test_arm_motion_sampling test_moving_shoulder test_packed_motion test_packed_xyz_reuse`: 12 passed, 0.011s.
- `python -m py_compile video_engine/arm_ik3d.py tests/test_eased_segment_reuse.py`: exit 0.
- 9999 stationary interpolations -> one scale operation; fixed segment lengths checked over 3001 world poses.
- Same environment, seven alternating timings per version, 10000 frames each, exact serialized JSON equality: timed hold-heavy 0.033037 -> 0.018242s, moving shoulder hold-heavy 0.072140 -> 0.048074s, timed all-moving 0.123439 -> 0.118033s. Sample CPU timings, not render throughput.

Changed: video_engine/arm_ik3d.py; tests/test_eased_segment_reuse.py; this checkpoint.
No paid API/new dependencies. No main merge, full-suite regression, renderer/GPU/4K validation or actual PC/mobile synchronization. Existing motion contract schema unchanged.
Next: evaluate long-sequence pose-copy cost or IK near-limit numerical robustness; integrate expanded QA at required milestone.
