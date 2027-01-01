# Run 36 — quality

Base: 7277f083472748b47b09601307287b7fb3d88b504bc42dbb7e9200aaf8d62f4a

Implemented: Measure multiple regions using one decoded RGB difference pass; compare single-region equivalence.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_multi_region_motion test_region_motion; exit 0, 4 passed, 0 failed/skipped in selected tests, 0.016s. Other unchanged tests not run. Overlay integration python -m unittest -v test_bimanual_scene_job: 1 passed in 5.660s, both arms rendered in medium camera/dramatic lighting, actual 160x96 H264 6 frames at 24fps, 6308 bytes; left/right region active 5/5 pairs; cache hit on repeat. Hand contact candidate [5,6), dialogue window [1,5). Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: refine physical contact and longer production scene.
