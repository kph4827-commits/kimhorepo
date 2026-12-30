# Render resume 125 — 2026-12-30 KST

Parent: acef5043b6af2faf167bae082de775d57d7d181b7c3bcc1e20918293d6800ec2

## Implementation
Stream a bounded private GLB snapshot with SHA-256 calculated in the same pass. Binary read requests capped at 1 MiB and size checked again during copy, including a source that grows after stat. Validate the exact snapshot header, JSON resource restrictions, animation/accessor budgets, and fingerprint before invoking Blender. No large binary bytes object is retained in the Python process. Temporary snapshot is cleaned on errors or unavailable renderer.

## Actual verification
- `python -m compileall -q video_engine/glb_preview.py tests/test_glb_preview.py`: exit 0.
- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_streamed_snapshot_matches_source_and_bounds_reads test_glb_preview.GLBPreviewTests.test_preflight_rejects_bad_identity_and_external test_glb_preview.GLBPreviewTests.test_single_cpu_turntable_avoids_rgb_copy test_glb_preview.GLBPreviewTests.test_global_orbit_step_limit_checks_midpoint_even_in_edge_chunk`: 4 passed (3.529 s), 0 failed/skipped, exit 0.
- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_streamed_snapshot_invalid_headers_rejected_before_blender test_glb_preview.GLBPreviewTests.test_actual_cpu_import_preview`: 2 passed (4.166 s), 0 failed/skipped, exit 0.
- Actual Blender CPU 1280x720 single-frame import and 64x64 two-frame 24 fps H.264 import passed; temporary artifacts removed.
- Synthetic GLB 16,777,832 bytes; identical metadata and fingerprint with prior full-read approach. Python tracemalloc peak 67,113,702 -> 2,106,590 bytes (96.86% reduction), same input/64 MiB cap. This is an isolated snapshot benchmark, not whole-process RSS, GPU memory, or render speed.
- Existing size/fingerprint/self-contained and malformed header rejection, growth cap, byte-identical private snapshot, and camera orbit guard verified. No production-scale model, full suite, 4K/60fps or physical mobile/PC test. No paid APIs.

## Next
Profile pose-signature memory on complex rigs and allow long continuous previews within shot budgets; maintain snapshot validation. Dedicated branch only; no main merge.
