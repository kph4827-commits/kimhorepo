# render checkpoint 106 — 2026-12-30 KST

Base: 1d920c57993ee308c43f91eb7020d54db50b2e85fd4cb84d8eeb548a4c4950d3
Branch: auto/render-20261227-1628
Manual start 11:29:31 KST. Compared main (behind 0), own HEAD, latest checkpoint and open issues. PC/mobile local uncommitted state unverified. Existing hourly schedule unchanged.

Changed: video_engine/glb_preview.py, tests/test_glb_preview.py.
Blender legacy weight actions mute only controlled shape-key curves during partial overrides; unplanned Blink retains 3 imported values and explicit Smile has 2, actual RGB frames vary. Full override and skeletal animation unchanged. Supports explicit raw RGB/pixel-sample budgets up to 1920x1080 area and existing 10M pixel-sample hard cap. Actual 1280x720 PNG plus HD integrated H264 preview; layered partial action unsupported (reject). Synthetic asset, not production appearance.

Executed: `PYTHONPATH=.:tests python -m unittest -v test_glb_preview` exit 0; 6 passed, 0 failed, 0 skipped; 21.507s unittest time. `python -m compileall -q eleventhfive` exit 0. Cross-role actual synthetic story→cache→motion→render→delivery smoke exit 0 (2 checks): one generation, one cache hit, 3 finite target/base vertices, 4 unique RGB frames / 4 at 1280x720 H.264 24fps, four shared particle objects with frame counts 4/4/0/0, two window gates passed. Combined HD delivery vs deliberate separate global+window validation: decode calls 2→1, wall 0.8262→0.4040s, identical measured stats. Full branch suites, real face quality and 1080p/4K video not verified; temporary samples removed. No paid API or model downloads.

Next: fixed world camera and larger asset quality, color/lighting presets, test 1080p sample.
