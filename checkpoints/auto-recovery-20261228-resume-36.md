# Run 36 — recovery

Base: 4fba8a6fd152a6d734a53227824ad74623ee007a2a0f4733c66f9d8530976d0b

Implemented: Reusable story job adapter slices global arm poses and routes verified rendering through existing cache; integration test.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_scene_job_cache test_render_job_cache; exit 0, 3 passed, 0 failed/skipped in selected tests, 0.008s. Other unchanged tests not run. Overlay integration python -m unittest -v test_bimanual_scene_job: 1 passed in 5.660s, both arms rendered in medium camera/dramatic lighting, actual 160x96 H264 6 frames at 24fps, 6308 bytes; left/right region active 5/5 pairs; cache hit on repeat. Hand contact candidate [5,6), dialogue window [1,5). Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: refine physical contact and longer production scene.
