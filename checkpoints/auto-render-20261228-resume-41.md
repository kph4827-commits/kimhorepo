# Auto development run 41 — render

Base: ab0307399fb11d5b7ee4d6194046a3926edc9f850e96d848ab32f09d80b482e2

Validate consecutive hard-linked PNGs once by inode/stat metadata; expose validated_png_decodes; 7 -> 4 decodes on actual 7-frame clip.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_png_validation_reuse test_render_link_policy test_render_hold_options` — 4 passed, 0 failed/skipped, 0.039 s, exit 0.
Shared overlay integration: `python -m unittest -v test_run41_lightweight_pipeline` (temporary alias of updated integration_tests/test_memory_lightweight_pipeline.py) — 1 passed, 5.133 s, exit 0. Real 7-frame 160x96 H.264 at 24 fps, 4 PNG decodes, 3 hold pairs passed, exact decoded reference comparison, second render request cache hit.

Allocation peaks are tracemalloc, not total RSS. No complete regression, main merge, GPU/4K or PC/mobile synchronization performed. Next: continue targeted profile and integration on latest branch heads.
