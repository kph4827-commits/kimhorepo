# quality round 68 — 2026-12-29 KST

Base: 90ab44f67d934faca3939e2cd86d7345acd866e4cd12fa1775380d384c7b8706

Precompute single-region ROI coordinates and reuse difference buffer; optional minimum activity fraction.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_single_region_buffer test_region_motion test_region_rgb_reuse test_multi_region_motion

```
test_precomputed_region_and_gate (test_single_region_buffer.SingleRegionBuffer.test_precomputed_region_and_gate) ... ok
test_invalid_region (test_region_motion.RegionTests.test_invalid_region) ... ok
test_localized_change (test_region_motion.RegionTests.test_localized_change) ... ok
test_rgb_skips_conversion_rgba_preserves_results (test_region_rgb_reuse.RGBRegionReuse.test_rgb_skips_conversion_rgba_preserves_results) ... ok
test_equivalence (test_multi_region_motion.MultiRegionTests.test_equivalence) ... ok
test_invalid (test_multi_region_motion.MultiRegionTests.test_invalid) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.008s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.455s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_arm_ik3d vector validations 8
video_engine.arm_ik3d vector validations 5
video_engine.base_decoded_quality ROI boundary calculations 12
video_engine.decoded_quality ROI boundary calculations 4
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. PNG LRU tradeoff: 3 cached frames instead of 2 reduces repeated decoding on 3-way alternating sample, increases memory cap; defaults unchanged. Camera filter refers to authored camera, override changes output only. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
