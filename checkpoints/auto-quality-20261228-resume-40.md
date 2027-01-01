# Auto development run 40 — quality

Base: 397ade3c5eb2672099b36fb605bc8e868aa5e471a714999dc50bf9e986299ec0

Store RGB frames as uint8; shared signed subtraction and in-place absolute difference. Exact report parity; Python allocation peak 6960296 -> 3214106 bytes on four 512x512 frames.

Lightweight tests: `PYTHONPATH=tests:. python -m unittest -v test_uint8_difference test_shared_difference test_hold_diagnostics` — 5 passed.
Integrated overlay: `python -m unittest -v test_memory_lightweight_pipeline` — 1 passed (5.639 s); actual 7-frame 160x96 H.264 sample, 4 rendered + 3 reused, hold pairs 3/3.

Allocation peaks measured with tracemalloc, not total RSS or Blender memory. Unique inode bytes are not physical disk block usage. Full regression and main merge not performed. Next: inspect latest branch head, preserve compatible behavior, profile next bottleneck, and apply focused tests.
