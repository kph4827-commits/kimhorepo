# quality checkpoint 105 — 2026-12-30 KST

Base: a0130d4b804bd13313bcdc7ba0664dd3a7c46b7ce55518c6cfb8c5cf9605c00f
Branch: auto/quality-20261227-1628
Manual start 11:23:45 KST. Compared main (behind 0), own HEAD, latest checkpoint and open issues. PC/mobile local uncommitted state unverified. Existing hourly schedule unchanged.

Changed: video_engine/decoded_quality.py, tests/test_multi_region_motion.py.
Independent fine/coarse thresholds for same physical crop share one difference mean, one decode. 2/255 amplitude active at .005 but inactive at .01; actual H264 test checks per-region policy and invalid threshold preflight. Cross-role rendered 64x64 clip fine 2 pairs, coarse 0, one decode.

Executed: `PYTHONPATH=.:tests python -m unittest -v test_multi_region_motion test_region_motion` exit 0; 6 passed, 0 failed, 0 skipped; 1.162s unittest time. `python -m compileall -q tenthfive` exit 0. Cross-role actual synthetic story→cache→motion→render→delivery smoke exit 0 (3 checks): one generation, one cache hit, 3 finite target/base vertices, 3 unique RGB frames / 3 at 64x64 H.264 24fps, four shared particle objects with frame counts 4/4/0, fine/coarse active pairs 2/0 in one decode, identical 24-frame particle window median 0.5115→0.1543ms over ten comparisons. Full branch suite and production quality not verified; temporary test media cleaned. No paid API or model downloads.

Next: objective real face/background benchmarks and threshold calibration.
