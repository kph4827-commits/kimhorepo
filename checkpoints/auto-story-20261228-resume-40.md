# Auto development run 40 — story

Base: 476f04b4098781e3056b59667082091e0975c8c34d50f80ef76f70ce83c6805a

Expand indexed v2 plan directly rather than build intermediate v1 plan and recurse; copy shared scene metadata once during packing. Exact output parity; Python allocation peak 382584 -> 270328 bytes for 400 jobs.

Lightweight tests: `PYTHONPATH=tests:. python -m unittest -v test_direct_plan_expansion test_indexed_scene_plan test_packed_scene_plan` — 3 passed.
Integrated overlay: `python -m unittest -v test_memory_lightweight_pipeline` — 1 passed (5.639 s); actual 7-frame 160x96 H.264 sample, 4 rendered + 3 reused, hold pairs 3/3.

Allocation peaks measured with tracemalloc, not total RSS or Blender memory. Unique inode bytes are not physical disk block usage. Full regression and main merge not performed. Next: inspect latest branch head, preserve compatible behavior, profile next bottleneck, and apply focused tests.
