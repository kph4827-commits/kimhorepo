# recovery checkpoint 110 — 2026-12-30 KST

Base: ecbe8782b1d93bbca402a807295778bb495cb7f0a3d25c5275b58c9bf14afea0
Branch: auto/recovery-20261227-1628
Manual start 11:06:57 KST. Existing hourly schedule unchanged. Compared main (behind 0), own HEAD, latest checkpoint, related open issues. PC/mobile local uncommitted changes not verified.

Changed: video_engine/character_asset_cache.py, tests/test_scene_character_bindings.py.
Opt-in required named morph targets; only referenced-node meshes with correctly shaped dense POSITION morph accessors counted, bounded metadata; bad count, unused mesh and missing target rejected on publish/cache hit. Story→cache integration original synthetic mesh 2 named targets, 1 generator call and 1 cache hit. This checks metadata/contract, not morph payload finiteness or semantic face quality.

Executed: `PYTHONPATH=.:tests python -m unittest -v test_scene_character_bindings test_character_asset_cache` exit 0; 21 passed, 0 failed, 0 skipped; 0.190s unittest time. `python -m compileall -q eighthfive` exit 0. Shared smoke checks story→cache, region decode comparison and VFX envelope→story cue exit 0 (3 checks). Full branch suite and production 1080p/4K not verified. Temporary test assets removed. No paid API or model downloads.

Next: Strict binary morph payload validation, bind actual approved facial character generation adapter.
