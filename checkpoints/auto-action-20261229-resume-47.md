# Auto development run 47 — action (2026-12-29 KST, manual continuation)

Base: a748cfbf3b350c669c95218d0434fdb6acf802159209189baa3c197c3e45f798
Main: 09b0f597952099d51e2db293f6beeb403161e4435ecb0b619fc801ca0f000a63
Issue #6 / PR #11. Same owned module and no remote branch path overlap in run 46 comparison; uncommitted PC/mobile state unknown.

Implemented: exact collinear two-bone IK for maximum reach and nonzero minimum reach; avoid pole projection and square root at those limits. Preserve direction for tiny nonzero target displacements using component division. Equal-length exact coincident target retains the existing deterministic pole choice. Fixed an observed wrong perpendicular elbow at an inner radius below 1e-12 and cancellation error for nearly equal large segment lengths. Intermediate non-boundary solver otherwise unchanged.

Verification:
- `PYTHONPATH=tests:. python -m unittest -v test_arm_reach_limits test_arm_ik3d test_arm_motion_sampling test_arm_motion_contract test_eased_segment_reuse test_timed_arm_motion` — 16 passed, 0 failed/skipped, 0.044s, exit 0.
- `PYTHONPATH=tests:. python -m unittest discover -s tests -p 'test_*.py' -v` — 33 passed, 0 failed/skipped, 0.051s, exit 0, in the restored 3D-arm-module test subset (not entire repository).
- `python -m py_compile video_engine/arm_ik3d.py tests/test_arm_reach_limits.py` — exit 0.
- 10000 unique out-of-reach targets, seven alternating timings, prevalidated solver: median 0.086266 -> 0.043951 s (49.1% lower). Same hand/shoulder/clamp and observed zero elbow displacement vs previous solver for this outer-reach fixture. Both segment lengths within 1e-12. Synthetic extreme inner radius test now returns exact collinear geometry, eliminating prior off-axis elbow displacement (3902.411 units for lengths 1000000 and 999999.999999). Not a representative character-scale error.

Changed: video_engine/arm_ik3d.py; tests/test_arm_reach_limits.py; this checkpoint.
No new dependencies/paid API, no merge, no render/GPU/4K/whole-repo test. Next: profile bimanual pose copy or improve near-limit interior numerical stability with explicit compatibility checks; run cross-branch rendering at required milestone.
