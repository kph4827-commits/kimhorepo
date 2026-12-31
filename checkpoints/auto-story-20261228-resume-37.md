# Run 37 — story

Base: ac6e2c351fcae33fe1ae8867f3ee076d0e7a1ef563f331fec38830953fb3261e

Implemented/lightweight: Preclassify cues and sweep nonoverlapping ordered intervals with fallback for irregular inputs. 200 cues/400 jobs old 0.026005s vs new 0.002039s, median of 5 repeats x3; exact output match.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_dialogue_sweep test_job_dialogue_windows test_job_direction; exit 0, 4 passed, 0 failed/skipped in selected tests, 0.002s. Other unchanged tests not run. Overlay integration python -m unittest -v test_lightweight_pipeline: 1 passed in 9.886s; actual 160x96 H264 4 frames at 24fps, baseline vs persistent decoded pixels exactly equal (MAE=0), fused regional delivery passes. Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: production integration and representative larger quality/performance samples.
