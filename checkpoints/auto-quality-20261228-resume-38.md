# Run 38 — quality

Base: 075223ddc5b1a84fc63cfff7f4d324bbd72be58646f708c58e920846ab5a5fea

Implemented/lightweight: Share full RGB difference between temporal and regional counters; measured absolute difference invocations 4→2 for 3-frame fused inspection, exact regression results.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_shared_difference test_fused_inspection test_multi_region_motion; exit 0, 4 passed, 0 failed/skipped in selected tests, 0.013s. Other unchanged tests not run. Overlay integration python -m unittest -v test_packed_lightweight_pipeline: 1 passed in 8.497s; actual 160x96 H264 4 frames at 24fps, exact decoded pixels and successful fused delivery. Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: expand representative scene/production integration.
