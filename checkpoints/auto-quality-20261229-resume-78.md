# Validate seam thresholds and reuse boundary set

Base: 2e6ce14b63e10bdaa4c05a4806f2438a1f487242a267e62da0ee651f6772bf5c

Reject invalid seam threshold types before metadata IO; reuse existing set when context_pairs=0 rather than reconstructing a duplicate set. Existing conversion count remains 4 for sparse seams.

Changed: video_engine/decoded_quality.py, tests/test_seam_rgb_budget.py.

Targeted local checks: `python -m unittest discover -s tests -v` in isolated fetched-source directory work3; 3 passed, 0 failed, 0 skipped, exit 0, 0.008s. This directory contains only the targeted tests and required dependencies, not the full repository. No production-resolution render, full test suite or GPU benchmark performed. No paid APIs. Next: expand cross-branch regression and validate production workload when the full repository is available.
