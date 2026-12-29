# quality round 66 — 2026-12-29 KST

Base: 6427a5efba6c6102477a3195412cc01e8988aa0837e83e4b1ffceaad22c97ffe

Merge equal pixel regions, reuse RGB difference buffer, optional per-region minimum activity check.

Focused tests (final exit 0): PYTHONPATH=.:tests python -m unittest -v test_region_grouping test_multi_region_motion test_region_slice_cache test_region_rgb_reuse

```
test_gate_and_buffer (test_region_grouping.RegionGrouping.test_gate_and_buffer) ... ok
test_shared_pixel_regions (test_region_grouping.RegionGrouping.test_shared_pixel_regions) ... ok
test_equivalence (test_multi_region_motion.MultiRegionTests.test_equivalence) ... ok
test_invalid (test_multi_region_motion.MultiRegionTests.test_invalid) ... ok
test_slice_math_once_per_region (test_region_slice_cache.RegionSliceCache.test_slice_math_once_per_region) ... ok
test_rgb_skips_conversion_rgba_preserves_results (test_region_rgb_reuse.RGBRegionReuse.test_rgb_skips_conversion_rgba_preserves_results) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.022s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.987s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured call counts, identical input and original GitHub code:
```
video_engine.base_decoded_quality region mean calls 8
video_engine.decoded_quality region mean calls 4
video_engine.base_storyboard job dicts 12 jobs reported 12
video_engine.storyboard job dicts 0 jobs reported 12
video_engine.base_arm_ik3d unsynchronized conversion joint checks 18
video_engine.arm_ik3d unsynchronized conversion joint checks 0
```

Remaining: full regression, main integration, high-resolution quality and end-to-end performance benchmark. Hardlink avoids copy only on supported same-filesystem paths; fallback copy preserved. Activity limits optional, not perceptual scoring. 64x64 CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
