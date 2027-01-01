# quality round 70 — 2026-12-29 KST

Base: 7c5435447c9273b62a239058a9a43813dd4d66fe20f2af0de8af02d29c4d8bc7

Exact RGB frames skip squared-error and pixel-mask calculation; optional minimum exact-frame fraction gate.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_exact_frame_gate test_pixel_mask_reuse test_worst_pixel_gate test_structural_quality_gate test_ssim_fast_identity_psnr

```
test_skip_exact_work (test_exact_frame_gate.ExactFrameGate.test_skip_exact_work) ... ok
test_reuse_and_worst (test_pixel_mask_reuse.PixelMaskReuse.test_reuse_and_worst) ... ok
test_worst_and_mean (test_worst_pixel_gate.WorstPixelGate.test_worst_and_mean) ... ok
test_exact_rgb_skips_structural_work (test_structural_quality_gate.StructuralQualityGate.test_exact_rgb_skips_structural_work) ... ok
test_worst_gate_combines (test_structural_quality_gate.StructuralQualityGate.test_worst_gate_combines) ... ok
test_identity_skips_contraction_and_conversion (test_ssim_fast_identity_psnr.IdentityPSNR.test_identity_skips_contraction_and_conversion) ... ok
test_optional_psnr_gate (test_ssim_fast_identity_psnr.IdentityPSNR.test_optional_psnr_gate) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.012s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.386s

OK
BOUNDED_PREVIEW frames=4 rendered=4 input_bytes=823 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code or mirrored IK equivalent:
```
video_engine.base_decoded_quality square calls 4 mask calls 4 mae 63.75
video_engine.decoded_quality square calls 1 mask calls 1 mae 63.75
explicit mirrored IK solves 5
reused mirror IK solves 0 equivalent True
```

Remaining: full regression, main integration, high-resolution quality, whole-system performance benchmark. Orbit is a fixed arc and cannot reuse static geometry frames because camera changes. RGB byte budget applies only to the LRU, not peak image/process memory. Mirroring does not model new asymmetric motion. Dry-run groups are intended work, not cache hits. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
