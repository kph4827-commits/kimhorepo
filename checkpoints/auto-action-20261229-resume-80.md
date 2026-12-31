# Avoid unused packed pose vector allocations

Base: c0f6c36468e0807d163d8aecff6eb5108d782d9c4fba386946ad7a3a8416c21c

Changed video_engine/arm_ik3d.py, tests/test_unused_pose_slices.py.

Targeted unit tests: 1 passed.

```
test_sparse_validation (test_unused_pose_slices.UnusedPoseSlices.test_sparse_validation) ... ok

----------------------------------------------------------------------
Ran 1 test in 0.001s

OK
```

Five-branch local integration: actual Blender/FFmpeg 8-frame 64x64 preview, two clips, seam 0.068019 (limit 0.08), context ratio 1.2883 (limit 2), compatible cache policy reused both clips, zero repeat rendering. Pixel-sample and decoded RGB budgets are estimates/payload accounting, not actual peak process RAM or GPU execution time. Full regression and production resolution not tested. Main branch unchanged.
