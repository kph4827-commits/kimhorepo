# Auto development run 41 — story

Base: 7da49fd8ffd85ac764f61abc261a4f9e4239d42c9f66d227a2276ecb03a60b27

Assign indexed scene IDs during first packing pass instead of revisiting all rows; exact output parity, 2471428 -> 2448492 bytes peak for 10000 jobs.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_one_pass_index test_indexed_scene_plan test_packed_scene_plan` — 3 passed, 0 failed/skipped, 0.004 s, exit 0.
Shared overlay integration: `python -m unittest -v test_run41_lightweight_pipeline` (temporary alias of updated integration_tests/test_memory_lightweight_pipeline.py) — 1 passed, 5.133 s, exit 0. Real 7-frame 160x96 H.264 at 24 fps, 4 PNG decodes, 3 hold pairs passed, exact decoded reference comparison, second render request cache hit.

Allocation peaks are tracemalloc, not total RSS. No complete regression, main merge, GPU/4K or PC/mobile synchronization performed. Next: continue targeted profile and integration on latest branch heads.
