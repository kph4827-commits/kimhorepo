# Auto development run 41 — quality

Base: 0d2c5aaebef2e91ac8b2e4e26d53ec4dc582f68ceabbbb89e8da4daf09dd1e89

Reuse uint8 signed absolute difference for exact pixel comparisons; int32 square avoids overflow; exact report parity, 10317971 -> 4788708 bytes peak for four 512x512 RGB pairs.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_integer_comparison test_uint8_difference test_shared_difference` — 4 passed, 0 failed/skipped, 0.071 s, exit 0.
Shared overlay integration: `python -m unittest -v test_run41_lightweight_pipeline` (temporary alias of updated integration_tests/test_memory_lightweight_pipeline.py) — 1 passed, 5.133 s, exit 0. Real 7-frame 160x96 H.264 at 24 fps, 4 PNG decodes, 3 hold pairs passed, exact decoded reference comparison, second render request cache hit.

Allocation peaks are tracemalloc, not total RSS. No complete regression, main merge, GPU/4K or PC/mobile synchronization performed. Next: continue targeted profile and integration on latest branch heads.
