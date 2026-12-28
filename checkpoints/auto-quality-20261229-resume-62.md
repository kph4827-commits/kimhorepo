# quality development round 62 — 2026-12-29 KST

Base: d2e02cb233def735bac05493168602f3fd93ba82c7c824dffc19b4be3d8c3ed9

Reuse pixel maximum and boolean mask buffers across frames; report worst affected frame and fraction.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_pixel_mask_reuse test_pixel_error_fraction test_compare_pixel_region

```
test_reuse_and_worst (test_pixel_mask_reuse.PixelMaskReuse.test_reuse_and_worst) ... ok
test_any_channel_and_roi_denominator (test_pixel_error_fraction.PixelErrorFraction.test_any_channel_and_roi_denominator) ... ok
test_region_only (test_compare_pixel_region.PixelRegion.test_region_only) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.010s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_preview_and_cache_coverage (test_preview_cache_pipeline.PreviewCachePipeline.test_preview_and_cache_coverage) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.581s

OK
PREVIEW_CACHE frames=4 rendered=2 input_bytes=280 hits=1 misses=1
```

Scope: targeted tests, not full-suite or subjective visual validation. Input-byte result is a small repeated bimanual pose case, not general rendering performance. Cache inspection hashes files; cached bytes count job requests rather than unique filesystem allocation. Main unchanged.
