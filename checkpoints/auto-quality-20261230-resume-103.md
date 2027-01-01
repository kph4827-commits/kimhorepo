# quality checkpoint 103 — 2026-12-30 KST

Base: b23d138766a98cf651eb34955bd9e6526e654d355af218b083cd89359d8190b2
Branch: auto/quality-20261227-1628
Manual start 11:06:57 KST. Existing hourly schedule unchanged. Compared main (behind 0), own HEAD, latest checkpoint, related open issues. PC/mobile local uncommitted changes not verified.

Changed: video_engine/decoded_quality.py, tests/test_multi_region_motion.py.
Per-region upper activity fraction works with lower activity gate and existing shared RGB subtraction. Actual lossless H.264 64x64 24fps four-frame synthetic two-region clip: expression pairs 3, background 0. Compared two independent region calls vs new shared gate, same activity results, actual decode calls 2→1; 0.4455→0.2439s single measurement, not general engine performance or true face quality.

Executed: `PYTHONPATH=.:tests python -m unittest -v test_multi_region_motion test_region_motion` exit 0; 5 passed, 0 failed, 0 skipped; 0.479s unittest time. `python -m compileall -q eighthfive` exit 0. Shared smoke checks story→cache, region decode comparison and VFX envelope→story cue exit 0 (3 checks). Full branch suite and production 1080p/4K not verified. Temporary test assets removed. No paid API or model downloads.

Next: Review real animated face clip and high-resolution regional motion thresholds.
