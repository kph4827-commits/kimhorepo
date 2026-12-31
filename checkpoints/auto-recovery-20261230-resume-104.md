# recovery verified checkpoint 104 — 2026-12-30 KST
Base: d4a02d8e92bbaba1c94a00cfd12aff1a5fb9831584e3dd608139912c489127f3
Branch: auto/recovery-20261227-1628
Changed: video_engine/character_asset_cache.py, tests/test_scene_character_bindings.py

Pass required rig metadata policy into individual generation; check before manifest or directory publication, also when reusing legacy unrigged bundles. Uses existing parsed capability result, no extra GLB parse or fingerprint scan; existing valid unrigged cache entries are preserved (strict consumers reject, nonstrict consumers unchanged). Representative positive rig metadata fixture and negative unlinked mesh: strict invalid generation publishes zero bundles and strict scene plan also rejects; prior nonstrict bundle unchanged. No full glTF/weight validation or actual AI/rig animation claim.

Test: `PYTHONPATH=.:tests python -m unittest -v test_character_asset_cache test_scene_character_bindings` exit 0, 19 passed/0 failed/0 skipped, 0.133s. `python -m compileall -q video_engine tests` exit 0. No full repository suite, model inference, paid API/GPU or visual benchmark. Next: licensed local generator and binary rig/texture/animation checks; actual 3D rendering from generated asset and cross-device integration not yet verified.
