# Unify packed-pose numeric validation

Base: 7ab86c01a97f194a6d46c3a6a1f3e7ce217b3b0de825dd5a81632a23d2ff4b9d

Use one direct coordinate loop for selected and skipped packed rows; selected rows now avoid 3 separate vector validator calls. Preserve numeric types and independent output vectors.

Changed: video_engine/arm_ik3d.py, tests/test_unused_pose_slices.py.

Targeted local checks: `python -m unittest discover -s tests -v` in isolated fetched-source directory work2; 4 passed, 0 failed, 0 skipped, exit 0, 0.004s. This directory contains only the targeted tests and required dependencies, not the full repository. No production-resolution render, full test suite or GPU benchmark performed. No paid APIs. Next: expand cross-branch regression and validate production workload when the full repository is available.
