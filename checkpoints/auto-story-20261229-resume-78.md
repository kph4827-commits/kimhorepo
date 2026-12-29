# Report peak scene job workload

Base: 30a6c2913709c069f1fb4bc27a51d141fcb71d519d2c2e660d4789e81cf2164d

Calculate peak per-job frame count, raw RGB bytes and pixel-sample workload from the existing split policy, without creating jobs. Verified against generated jobs across 3 split limits.

Changed: video_engine/story_scene_contract.py, tests/test_scene_sample_budget.py.

Targeted local checks: `python -m unittest discover -s tests -v` in isolated fetched-source directory work5; 3 passed, 0 failed, 0 skipped, exit 0, 0.004s. This directory contains only the targeted tests and required dependencies, not the full repository. No production-resolution render, full test suite or GPU benchmark performed. No paid APIs. Next: expand cross-branch regression and validate production workload when the full repository is available.
