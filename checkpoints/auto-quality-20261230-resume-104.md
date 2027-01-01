# quality checkpoint 104 — 2026-12-30 KST

Base: 89d6d3168a04d16cd2a8aaa0b6f55fdfb27792572e6e40c93353fdce844b12ef
Branch: auto/quality-20261227-1628
Manual start 11:12:58 KST. Compared main (behind 0), own HEAD, latest checkpoint and open issues. PC/mobile local uncommitted state unverified. Existing hourly schedule unchanged.

Changed: video_engine/decoded_quality.py, tests/test_multi_region_motion.py.
Reuse the existing delivery RGB pass and shared min/max validation; reject inverted limits before decode. Actual synthetic H264 region test and actual story-driven preview comparison: 2→1 RGB decodes, 0.4811→0.2852 seconds (single representative sample), same region metrics. Not a general speed claim.

Executed: `PYTHONPATH=.:tests python -m unittest -v test_multi_region_motion test_region_motion` exit 0; 5 passed, 0 failed, 0 skipped; 0.859s unittest time. `python -m compileall -q ninthfive` exit 0. Cross-role actual synthetic story→cache→render→delivery smoke exit 0 (2 checks): one generation, one cache hit, 3 finite morph vertices, 2 unique RGB frames / 3 at 64x64 H.264 24fps, two decode passes reduced to one with same regional measurements (0.4811→0.2852 seconds). Full branch test suite and production quality not verified; temporary samples cleaned. No paid API or model downloads.

Next: real face/background stability benchmarks at higher resolution.
