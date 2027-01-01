# Run 37 — quality

Base: 5620e4d2dd7dfc1fa4c285a0ef6557d1f33f38c556c4f7ae9bc5af67df34b300

Implemented/lightweight: Fuse delivery luminance and multiple regions into one pixel decode instead of two; synthetic equality and decode spy count 1. FFprobe timestamp scan remains.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_fused_inspection test_luminance_diagnostics test_multi_region_motion; exit 0, 6 passed, 0 failed/skipped in selected tests, 0.02s. Other unchanged tests not run. Overlay integration python -m unittest -v test_lightweight_pipeline: 1 passed in 9.886s; actual 160x96 H264 4 frames at 24fps, baseline vs persistent decoded pixels exactly equal (MAE=0), fused regional delivery passes. Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: production integration and representative larger quality/performance samples.
