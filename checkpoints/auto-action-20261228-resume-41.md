# Auto development run 41 — action

Base: 8b5faae267818945309c33a408f04c7d3ff7767c6590154fd85872f97def6ee6

Store remapped offsets only for contact event frames, preserving original order and terminal events. Exact parity; tracemalloc 4922796 -> 4569420 bytes for 10000 poses and sparse events.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_sparse_hold_events test_motion_holds test_bimanual_motion` — 5 passed, 0 failed/skipped, 0.005 s, exit 0.
Shared overlay integration: `python -m unittest -v test_run41_lightweight_pipeline` (temporary alias of updated integration_tests/test_memory_lightweight_pipeline.py) — 1 passed, 5.133 s, exit 0. Real 7-frame 160x96 H.264 at 24 fps, 4 PNG decodes, 3 hold pairs passed, exact decoded reference comparison, second render request cache hit.

Allocation peaks are tracemalloc, not total RSS. No complete regression, main merge, GPU/4K or PC/mobile synchronization performed. Next: continue targeted profile and integration on latest branch heads.
