# render checkpoint 104 — 2026-12-30 KST

Base: da6c87535839ca28fb512a7d3dd8413acc2dc12cd347ea6ced831de9837c0171
Branch: auto/render-20261227-1628
Manual start 11:12:58 KST. Compared main (behind 0), own HEAD, latest checkpoint and open issues. PC/mobile local uncommitted state unverified. Existing hourly schedule unchanged.

Changed: video_engine/glb_preview.py, tests/test_glb_preview.py.
Explicit milliweight timeline v1, validates named imported shape targets, binds handles once and clears imported shape-key actions only on explicit static preview. Rejects simultaneous imported animation to avoid blend conflicts. Synthetic triangle H264 preview 64x64/24fps, three frames, actual 2 different RGB frames and 2 unique morph signatures. Initial test failed because imported shape action overrode values; fixed and reran.

Executed: `PYTHONPATH=.:tests python -m unittest -v test_glb_preview` exit 0; 5 passed, 0 failed, 0 skipped; 14.209s unittest time. `python -m compileall -q ninthfive` exit 0. Cross-role actual synthetic story→cache→render→delivery smoke exit 0 (2 checks): one generation, one cache hit, 3 finite morph vertices, 2 unique RGB frames / 3 at 64x64 H.264 24fps, two decode passes reduced to one with same regional measurements (0.4811→0.2852 seconds). Full branch test suite and production quality not verified; temporary samples cleaned. No paid API or model downloads.

Next: blend independent skeleton animation and expression tracks; production face asset, 1080p/4K.
