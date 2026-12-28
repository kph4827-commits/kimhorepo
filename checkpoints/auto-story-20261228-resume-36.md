# Run 36 — story

Base: 2098ad988a4acac5e22981bad88306794e9a04b49616e46fafc63e0d6d2becb5

Implemented: Job-local clipped dialogue windows and character IDs; unknown/sub-frame cues pending on first chunk only, no actual audio generation.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_job_dialogue_windows test_job_direction test_scene_job_minimum; exit 0, 4 passed, 0 failed/skipped in selected tests, 0.007s. Other unchanged tests not run. Overlay integration python -m unittest -v test_bimanual_scene_job: 1 passed in 5.660s, both arms rendered in medium camera/dramatic lighting, actual 160x96 H264 6 frames at 24fps, 6308 bytes; left/right region active 5/5 pairs; cache hit on repeat. Hand contact candidate [5,6), dialogue window [1,5). Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: refine physical contact and longer production scene.
