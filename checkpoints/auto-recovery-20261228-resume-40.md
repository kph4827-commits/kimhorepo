# Auto development run 40 — recovery

Base: 9b2321a6036441fe97f4e0e3f8bddf853628b1ff063610ec0680b56bfcaefaa4

Preflight all job bounds without expanding slices; prepare/render each job in sequence; shared validation helper. Three-job test verifies prepare/render alternation; one prepared job in flight rather than three.

Lightweight tests: `PYTHONPATH=tests:. python -m unittest -v test_batch_streaming test_batch_preflight test_cache_hash_budget` — 4 passed.
Integrated overlay: `python -m unittest -v test_memory_lightweight_pipeline` — 1 passed (5.639 s); actual 7-frame 160x96 H.264 sample, 4 rendered + 3 reused, hold pairs 3/3.

Allocation peaks measured with tracemalloc, not total RSS or Blender memory. Unique inode bytes are not physical disk block usage. Full regression and main merge not performed. Next: inspect latest branch head, preserve compatible behavior, profile next bottleneck, and apply focused tests.
