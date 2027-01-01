# Bound decoded seam prefix RGB payload

Base: 94b905a5e0f1822be4080dfaf327031fa2cb7472fd07cfd46fa25e25b6e3d1fe

Changed video_engine/decoded_quality.py, tests/test_seam_rgb_budget.py.

Targeted unit tests: 2 passed.

```
test_prefix_budget (test_seam_rgb_budget.SeamRGBBudget.test_prefix_budget) ... ok
test_only_adjacent_frames_converted (test_sparse_seam_conversion.SparseSeams.test_only_adjacent_frames_converted) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.003s

OK
```

Five-branch local integration: actual Blender/FFmpeg 8-frame 64x64 preview, two clips, seam 0.068019 (limit 0.08), context ratio 1.2883 (limit 2), compatible cache policy reused both clips, zero repeat rendering. Pixel-sample and decoded RGB budgets are estimates/payload accounting, not actual peak process RAM or GPU execution time. Full regression and production resolution not tested. Main branch unchanged.
