# Auto development run 41 — recovery

Base: ef6bfd19216e71944824bbb6601b60bdc76700bb29a1589eedaef36684c3e1cc

Reuse precomputed key on cache hit (2 -> 1 input key computations), still fingerprint artifact; reject changed input during rendering before publication. Integration confirms second request hits cache.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_cache_key_reuse test_cache_hash_budget test_batch_streaming` — 5 passed, 0 failed/skipped, 0.007 s, exit 0.
Shared overlay integration: `python -m unittest -v test_run41_lightweight_pipeline` (temporary alias of updated integration_tests/test_memory_lightweight_pipeline.py) — 1 passed, 5.133 s, exit 0. Real 7-frame 160x96 H.264 at 24 fps, 4 PNG decodes, 3 hold pairs passed, exact decoded reference comparison, second render request cache hit.

Allocation peaks are tracemalloc, not total RSS. No complete regression, main merge, GPU/4K or PC/mobile synchronization performed. Next: continue targeted profile and integration on latest branch heads.
