# render checkpoint 131 — 2026-12-31 KST

Base: 5e87a26274a75b8ea80af877be656aa2a94099f6864b48e164aa18f60091b121
Branch: auto/render-20261227-1628

## Implemented / optimization
Static renderer uses private hardlinks for reused frames. Reuse dimension, nonuniform-pixel and hash validation only for same inode after worker exits; copy fallbacks remain decoded. Exact pixel and logical PNG byte validation retained. Measured PNG decodes 3 -> 2 in hardlink+copy test; actual A/B/A/B 64x64 rendered H.264 exact decoded bytes.

## Changed files
- video_engine/glb_preview.py
- tests/test_glb_preview.py

## Actual validation
`PYTHONPATH=tests:. python -m unittest -v test_glb_preview.StaticFrameReuseTests.test_png_validation_skips_only_shared_private_inode test_glb_preview.StaticFrameReuseTests.test_nonconsecutive_static_camera_states_reuse_exact_frames test_glb_preview.StaticFrameReuseTests.test_static_reuse_rejects_dynamic_inputs_before_io`

3/3 passed, 0 failed, 0 skipped, 11.323s; exit 0. `python -m compileall -q dec31next` exit 0. Focused tests only; unrelated suites and full 1080p/4K, GPU training, real device sync not executed. No paid API. No full production-quality claim. Wall-clock performance before/after not measured; actual workload counts above. Main not modified.

## Next
Broader rig/texture rendering and 1080p+ performance profiling pending.
