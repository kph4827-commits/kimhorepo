# Run 38 — story

Base: dff6257254dc7cb32c0909339340c15fb2b4a1e4d0bf69a304fa7759992e3d6a

Implemented/lightweight: Factor shared scene camera/cast and FPS into a compact plan; 30-job JSON 11226→7939 bytes (compact separators), exact round trip.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_packed_scene_plan test_job_dialogue_windows test_dialogue_sweep; exit 0, 4 passed, 0 failed/skipped in selected tests, 0.005s. Other unchanged tests not run. Overlay integration python -m unittest -v test_packed_lightweight_pipeline: 1 passed in 8.497s; actual 160x96 H264 4 frames at 24fps, exact decoded pixels and successful fused delivery. Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: expand representative scene/production integration.
