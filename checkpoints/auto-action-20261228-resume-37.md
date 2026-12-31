# Run 37 — action

Base: 48e6f604686cfacfca295ec6d29dd047b97fbcc1a861c93d0735a17d2cfbd0d2

Implemented/lightweight: Hoist validated invariant inputs and segment deltas; remove duplicate norm calculation. 3001 poses old 0.115243s vs new 0.067748s, median of 5 repeats x3; exact output match.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_motion_optimized test_timed_arm_motion test_bimanual_motion; exit 0, 6 passed, 0 failed/skipped in selected tests, 0.002s. Other unchanged tests not run. Overlay integration python -m unittest -v test_lightweight_pipeline: 1 passed in 9.886s; actual 160x96 H264 4 frames at 24fps, baseline vs persistent decoded pixels exactly equal (MAE=0), fused regional delivery passes. Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: production integration and representative larger quality/performance samples.
