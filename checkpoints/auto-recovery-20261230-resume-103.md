# recovery verified checkpoint 103 — 2026-12-30 KST

Base: 32e465ac146400091886415ba4a79d04b8a87294c3a78e1ac09a1037b84b56b6
Branch: auto/recovery-20261227-1628
Changed: video_engine/character_asset_cache.py, tests/test_scene_character_bindings.py

New scene-to-character materialization reuses cast/preflight, shared local lease, verified bundle loader and byte budget. Two identities across two scenes: two generator calls, zero extra binder cache reads on generation, then zero generator calls and two cache reads on retry. Actual procedural CPU 2D front/side PNGs (4 total) verified; caller-provided local test backend also validated. Reject malformed request / 3D mismatch before starting, existing immutable entries survive partial failure. No trained model, GPU, paid API, photorealistic or actual rig animation claim.

Tests in isolated branch snapshot: `PYTHONPATH=.:tests python -m unittest -v test_character_asset_cache test_scene_character_bindings` exit 0, 18 passed/0 failed/0 skipped, 0.099s. `python -m compileall -q againfive` exit 0. Full suite and unrelated rendering/model inference not run. No paid API. Wall-clock performance not benchmarked. PC/mobile uncommitted state unavailable.

Next: Integrate licensed trained local generator, improve rig/texture verification, actually render generated 3D character and test cross-device coordination. Caller-supplied external model license remains responsibility.
