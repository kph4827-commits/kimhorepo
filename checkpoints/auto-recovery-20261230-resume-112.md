# recovery checkpoint 112 — 2026-12-30 KST

Base: f443699a83cccc2e4f6156362d0421fa58950be66c52edacf4b46ebe49bb459e
Branch: auto/recovery-20261227-1628
Manual start 11:23:45 KST. Compared main (behind 0), own HEAD, latest checkpoint and open issues. PC/mobile local uncommitted state unverified. Existing hourly schedule unchanged.

Changed: video_engine/character_asset_cache.py, tests/test_scene_character_bindings.py.
Strict required morph targets now validate base POSITION binary and optional dense float VEC3 NORMAL/TANGENT target deltas with consistent counts and bounds. Nonfinite base/target and invalid tangent accessor rejected; shared base/normal accessor scanned once. Existing non-strict metadata mode unchanged. Base normals/tangents, direction normalization, sparse/quantized formats and semantic quality not certified.

Executed: `PYTHONPATH=.:tests python -m unittest -v test_scene_character_bindings test_character_asset_cache` exit 0; 21 passed, 0 failed, 0 skipped; 0.132s unittest time. `python -m compileall -q tenthfive` exit 0. Cross-role actual synthetic story→cache→motion→render→delivery smoke exit 0 (3 checks): one generation, one cache hit, 3 finite target/base vertices, 3 unique RGB frames / 3 at 64x64 H.264 24fps, four shared particle objects with frame counts 4/4/0, fine/coarse active pairs 2/0 in one decode, identical 24-frame particle window median 0.5115→0.1543ms over ten comparisons. Full branch suite and production quality not verified; temporary test media cleaned. No paid API or model downloads.

Next: validate base normal/tangent when present, integrate actual licensed learned generation adapter.
