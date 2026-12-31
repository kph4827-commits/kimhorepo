# Run 36 — action

Base: e7f234cc133536d9b1238d09533f3a5561a8cf10501cecd70632d16274248d78

Implemented: Synchronized bimanual motion contract with hand-proximity contact candidate window (not collision physics).

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_bimanual_motion test_moving_shoulder; exit 0, 4 passed, 0 failed/skipped in selected tests, 0.002s. Other unchanged tests not run. Overlay integration python -m unittest -v test_bimanual_scene_job: 1 passed in 5.660s, both arms rendered in medium camera/dramatic lighting, actual 160x96 H264 6 frames at 24fps, 6308 bytes; left/right region active 5/5 pairs; cache hit on repeat. Hand contact candidate [5,6), dialogue window [1,5). Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: refine physical contact and longer production scene.
