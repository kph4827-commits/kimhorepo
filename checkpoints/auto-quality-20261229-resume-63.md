# quality development round 63 — 2026-12-29 KST

Base: 9f7f3a59382660300f1ff8d0c811b201eecc856ccf1c94259c8c4df99f4d5977

Worst-frame pixel error fraction threshold complements global mean threshold.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_worst_pixel_gate test_pixel_mask_reuse test_pixel_error_fraction

```
test_worst_and_mean (test_worst_pixel_gate.WorstPixelGate.test_worst_and_mean) ... ok
test_reuse_and_worst (test_pixel_mask_reuse.PixelMaskReuse.test_reuse_and_worst) ... ok
test_any_channel_and_roi_denominator (test_pixel_error_fraction.PixelErrorFraction.test_any_channel_and_roi_denominator) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.005s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.033s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Scope: targeted tests, no full-suite, subjective visual quality or overall performance benchmark. Pixel comparison uses decoded self-reference, not perceptual validation. Motion byte budget limits serialized input not total process memory. Main unchanged.
