# quality round 64 — 2026-12-29 KST

Base: b6edf8f61171d667d70a3ceaabf9caa6bf3fe5c09a8da1df1999a71fe49b17bb

Worst-frame block luminance similarity gate combined with other gates; exact RGB matches skip redundant structural work.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_structural_quality_gate test_worst_pixel_gate test_ssim_fast_identity_psnr

```
test_exact_rgb_skips_structural_work (test_structural_quality_gate.StructuralQualityGate.test_exact_rgb_skips_structural_work) ... ok
test_worst_gate_combines (test_structural_quality_gate.StructuralQualityGate.test_worst_gate_combines) ... ok
test_worst_and_mean (test_worst_pixel_gate.WorstPixelGate.test_worst_and_mean) ... ok
test_identity_skips_contraction_and_conversion (test_ssim_fast_identity_psnr.IdentityPSNR.test_identity_skips_contraction_and_conversion) ... ok
test_optional_psnr_gate (test_ssim_fast_identity_psnr.IdentityPSNR.test_optional_psnr_gate) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.006s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.747s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Actual baseline/current call counts from GitHub base sources and modified local sources:
```
video_engine.base_arm_ik3d validator_calls 15
video_engine.arm_ik3d validator_calls 9
video_engine.base_render_job_cache key_calls 4
video_engine.render_job_cache key_calls 2
```

Remaining: larger render-quality and performance benchmarks, full regression and branch integration into main. This is a bounded 64x64 CPU preview and decoded self-reference, not perceptual quality validation or proof of full system speedup. Main not modified.
