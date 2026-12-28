# Run 35 — quality

Base: 9f17adf04012eabb17081db2b10fa2c333d4936bc7961bd4c1c8e5d7b9d5ec1a

Implemented: Localized normalized region RGB motion from frames or decoded video.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_region_motion test_luminance_diagnostics; exit 0, 5 passed, 0 failed/skipped in selected tests, 0.015s. Other unchanged tests not run. Overlay integration python -m unittest -v test_cached_directed_render: 1 passed in 5.045s, real tracking+dramatic 160x96 H264 6 frames at 24fps; 6071 bytes; 5/5 region pairs active. Actual render/cache miss 3.9791s, repeat verified cache hit 0.000160s; renderer called once. Temporary media removed, no audio. No full merged regression, main/mobile changes or paid API. Next: production integration, longer scenes and further cinematic quality.
