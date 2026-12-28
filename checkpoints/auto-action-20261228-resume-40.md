# Auto development run 40 — action

Base: 6dae4010337757d2122825cf62b45887775a7a6f4327fca4a0a859d9ac4e60a2

Shared pose serializer; stream moving shoulder origins and solved timed poses, avoiding intermediate lists. Exact output parity; Python allocation peak 3465048 -> 2826272 bytes.

Lightweight tests: `PYTHONPATH=tests:. python -m unittest -v test_streamed_moving_origins test_moving_shoulder test_timed_arm_motion` — 5 passed.
Integrated overlay: `python -m unittest -v test_memory_lightweight_pipeline` — 1 passed (5.639 s); actual 7-frame 160x96 H.264 sample, 4 rendered + 3 reused, hold pairs 3/3.

Allocation peaks measured with tracemalloc, not total RSS or Blender memory. Unique inode bytes are not physical disk block usage. Full regression and main merge not performed. Next: inspect latest branch head, preserve compatible behavior, profile next bottleneck, and apply focused tests.
