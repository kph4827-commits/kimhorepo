# Run 35 — recovery

Base: 75e70a571fc1380611b5ef5bf9228844ac65fa68d5312c8648c451399a91b992

Implemented: Render job cache with input/version key, atomic directory publication, verified cache hit and rejection of corrupt content; includes integration test.

Targeted local snapshot: PYTHONPATH=tests:. python -m unittest -v test_render_job_cache test_stage_cache_key; exit 0, 3 passed, 0 failed/skipped in selected tests, 0.015s. Other unchanged tests not run. Overlay integration python -m unittest -v test_cached_directed_render: 1 passed in 5.045s, real tracking+dramatic 160x96 H264 6 frames at 24fps; 6071 bytes; 5/5 region pairs active. Actual render/cache miss 3.9791s, repeat verified cache hit 0.000160s; renderer called once. Temporary media removed, no audio. No full merged regression, main/mobile changes or paid API. Next: production integration, longer scenes and further cinematic quality.
