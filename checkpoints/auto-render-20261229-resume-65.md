# render round 65 — 2026-12-29 KST

Base: dcda55e574a38c1e9a64fa6376fbc033c22f4917d83d877db8b38fb6b6d9bd62

Bound unique PNG bytes during inspection before offending PNG decode; remove unnecessary RGB copies in edge-preserving median filter.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_png_byte_budget test_png_pair_cache test_edge_denoise

```
test_rgb_denoise_no_extra_conversion (test_png_byte_budget.PNGByteBudget.test_rgb_denoise_no_extra_conversion) ... ok
test_unique_bytes (test_png_byte_budget.PNGByteBudget.test_unique_bytes) ... ok
test_symmetric_pair_once (test_png_pair_cache.PNGPairCache.test_symmetric_pair_once) ... ok
test_detail_guard (test_edge_denoise.EdgeDenoise.test_detail_guard) ... ok
test_render (test_edge_denoise.EdgeDenoise.test_render) ... ok

----------------------------------------------------------------------
Ran 5 tests in 4.044s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.149s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Actual baseline/current call counts with identical input and original GitHub code:
```
video_engine.base_storyboard tail boundary reads 512
video_engine.storyboard tail boundary reads 10
video_engine.base_blender_smoke RGB conversion calls 2
video_engine.blender_smoke RGB conversion calls 0
video_engine.base_arm_ik3d unsynchronized joint checks 27
video_engine.arm_ik3d unsynchronized joint checks 0
```

Remaining: full regression, branch integration, high-resolution quality and end-to-end performance. PNG budget is checked after render, during inspection; it does not prevent render-time disk use. Timed tolerance is opt-in; mean/gap/coverage policies remain. 64x64 CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
