# quality development round 61 — 2026-12-29 KST

Base: 67e0ea8a426bd4f38439c439e9352471f352c0e62a388264803329821a7fe2dc

Optional per-pixel error fraction gate for any channel above threshold, including selected ROI.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_pixel_error_fraction test_compare_pixel_region test_frame_psnr_gate

```
test_any_channel_and_roi_denominator (test_pixel_error_fraction.PixelErrorFraction.test_any_channel_and_roi_denominator) ... ok
test_region_only (test_compare_pixel_region.PixelRegion.test_region_only) ... ok
test_worst_frame_gate (test_frame_psnr_gate.FramePSNRGate.test_worst_frame_gate) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.006s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_planned_render_and_cache_inspect (test_planned_reuse_pipeline.PlannedReusePipeline.test_planned_render_and_cache_inspect) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.499s

OK
PLANNED_REUSE frames=4 rendered=2 source_map=[None,None,0,1] verified_cache_hit=True
```

Scope: targeted tests only, no full-suite, performance benchmark or subjective visual quality validation. Self-reference pixel comparison verifies gate mechanics. Cache inspection verifies file hash, not a cheap existence-only probe. Main unchanged.
