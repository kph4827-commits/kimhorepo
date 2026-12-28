# Run 37 — recovery

Base: 75ba42974565ef2495ef6aeb684b0c823b6fef26329ab28308329dd47a9f5adc

Implemented/lightweight: Skip redundant second hash after own atomic cache publish; verified hit still hashes; mock counts miss 2 to 1, hit 1, bounded batch scene jobs and optional persistent render setting.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_cache_hash_budget test_render_job_cache; exit 0, 4 passed, 0 failed/skipped in selected tests, 0.004s. Other unchanged tests not run. Overlay integration python -m unittest -v test_lightweight_pipeline: 1 passed in 9.886s; actual 160x96 H264 4 frames at 24fps, baseline vs persistent decoded pixels exactly equal (MAE=0), fused regional delivery passes. Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: production integration and representative larger quality/performance samples.
