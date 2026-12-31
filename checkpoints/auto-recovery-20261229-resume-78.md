# Reject packed cache requests before pose expansion

Base: 581ad6b64e7784bde65c6339192364ce884712d0e67c3fcfa1162443ccfeaee4

Move per-job resource preflight before packed motion unpacking; direct calls validate bounds once instead of twice. Rejected 1000-row packed input skips entire unpack; valid cache hit preserved.

Changed: video_engine/render_job_cache.py, tests/test_preview_resource_cache.py.

Targeted local checks: `python -m unittest discover -s tests -v` in isolated fetched-source directory work4; 3 passed, 0 failed, 0 skipped, exit 0, 0.077s. This directory contains only the targeted tests and required dependencies, not the full repository. Cross-branch renderer and motion dependencies fetched from the matching current 담당 1/2 heads. No production-resolution render, full test suite or GPU benchmark performed. No paid APIs. Next: expand cross-branch regression and validate production workload when the full repository is available.
