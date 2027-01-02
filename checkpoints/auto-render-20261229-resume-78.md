# Reject render workload before orbit planning

Base: 8f5aa1a30f2043823b612403012adb0304067048e57f49b3627b340251e28539

Reject impossible pixel-sample budgets before orbit/geometry planning; consolidate duplicate resolution/sample/PNG cache validation. Mock verifies orbit and geometry planners are not called on rejected input.

Changed: video_engine/blender_smoke.py, tests/test_pixel_sample_budget.py.

Targeted local checks: `python -m unittest discover -s tests -v` in isolated fetched-source directory work1; 3 passed, 0 failed, 0 skipped, exit 0, 0.003s. This directory contains only the targeted tests and required dependencies, not the full repository. No production-resolution render, full test suite or GPU benchmark performed. No paid APIs. Next: expand cross-branch regression and validate production workload when the full repository is available.
