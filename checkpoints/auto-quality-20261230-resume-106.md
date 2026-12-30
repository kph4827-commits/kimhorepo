# quality checkpoint 106 — 2026-12-30 KST

Base: d68a45b01b5eac02e2ac0205703ec155199c3fbb9ea3ae336d3c6729f67000a2
Branch: auto/quality-20261227-1628
Manual start 11:29:31 KST. Compared main (behind 0), own HEAD, latest checkpoint and open issues. PC/mobile local uncommitted state unverified. Existing hourly schedule unchanged.

Changed: video_engine/decoded_quality.py, tests/test_multi_region_motion.py.
Window-local min/max region activity gates reuse shared per-region pixel mean and exclude cross-cut difference. Actual H264 4-frame scene-cut fixture global 1 active pair, per-window 0, one decode. Invalid bounds fail before decode. Actual HD integration combined vs deliberately separate global/window passes: 2→1 decoder calls, 0.8262→0.4040s, identical global and window results (single sample).

Executed: `PYTHONPATH=.:tests python -m unittest -v test_multi_region_motion test_region_motion` exit 0; 7 passed, 0 failed, 0 skipped; 1.677s unittest time. `python -m compileall -q eleventhfive` exit 0. Cross-role actual synthetic story→cache→motion→render→delivery smoke exit 0 (2 checks): one generation, one cache hit, 3 finite target/base vertices, 4 unique RGB frames / 4 at 1280x720 H.264 24fps, four shared particle objects with frame counts 4/4/0/0, two window gates passed. Combined HD delivery vs deliberate separate global+window validation: decode calls 2→1, wall 0.8262→0.4040s, identical measured stats. Full branch suites, real face quality and 1080p/4K video not verified; temporary samples removed. No paid API or model downloads.

Next: validate localized seams and reference face appearance on representative assets.
