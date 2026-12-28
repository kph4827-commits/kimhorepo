# Auto development run 40 — render

Base: e3c9c481bf28ba0a0b685c434613181f657c5b4cd56dc3563c62cdcf4d40c278

Reuse consecutive static-frame PNGs using hard links within the temporary directory, falling back to copies. Report unique inode bytes and count. 7-frame sample: 197682 logical bytes, 112746 unique inode bytes, 4 unique files; all 3 hold pairs passed.

Lightweight tests: `PYTHONPATH=tests:. python -m unittest -v test_render_link_policy test_render_hold_options` — 3 passed.
Integrated overlay: `python -m unittest -v test_memory_lightweight_pipeline` — 1 passed (5.639 s); actual 7-frame 160x96 H.264 sample, 4 rendered + 3 reused, hold pairs 3/3.

Allocation peaks measured with tracemalloc, not total RSS or Blender memory. Unique inode bytes are not physical disk block usage. Full regression and main merge not performed. Next: inspect latest branch head, preserve compatible behavior, profile next bottleneck, and apply focused tests.
