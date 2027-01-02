# Render pixel-sample preflight budget

Base: 03489bd0cb1e8e2434fc819fa3054be426bebf0e819fb926dacfa444ed8da730

Changed video_engine/blender_smoke.py, tests/test_pixel_sample_budget.py, tests/test_preview_resources.py.

Targeted unit tests: 2 passed.

```
test_boundary (test_pixel_sample_budget.PixelSampleBudget.test_boundary) ... ok
test_budget (test_preview_resources.PreviewResources.test_budget) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.004s

OK
```

Five-branch local integration: actual Blender/FFmpeg 8-frame 64x64 preview, two clips, seam 0.068019 (limit 0.08), context ratio 1.2883 (limit 2), compatible cache policy reused both clips, zero repeat rendering. Pixel-sample and decoded RGB budgets are estimates/payload accounting, not actual peak process RAM or GPU execution time. Full regression and production resolution not tested. Main branch unchanged.
