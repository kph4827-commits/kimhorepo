# Run 33 — recovery

Base: 0b126a0ba1fd5ddaff6d6d5380379f757febde7a2839f49f44dacb326f3d1c28

Implemented: Stage cache key binds stage/version/inputs to verified content; includes runnable cross-branch integration test (requires merged or overlay modules).

Local targeted snapshot: python -m unittest discover -s tests -v; exit 0, 8 passed, 0 failed/skipped, 0.009s. Cross-branch overlay integration (test_cross_branch_3d_pipeline): 1 passed, 4.090s; 96x96 H264 8 frames at 24fps, 4027 bytes, 0 dark frames and zero bad cadence gaps. Artifacts removed after verification. Story snapshot uses quality av_alignment.py test-only overlay. No branch merge, full repository regression, paid API, or main/mobile changes. Next: integrate into full repository and extend original scene quality.
