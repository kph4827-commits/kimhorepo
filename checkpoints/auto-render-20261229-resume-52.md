# Auto development 52 — render

Base: 2622ed5cb33b4e3f6be5d64eb15b73599ab92b4f916bf051415522918e0fcca0

Optional portable CPU 3x3 median PNG denoise; Blender build lacked OpenImageDenoise, native attempt failed, replaced with explicitly identified CPU postfilter. Process unique hard-linked PNGs only; 4-frame actual integration filters 2 unique renders. Default off; can soften detail, not native AI denoising.

Changes: video_engine/blender_smoke.py, tests/test_render_denoise.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_render_denoise test_studio_render_budget test_high_angle_rgb_png

```
test_actual_denoise (test_render_denoise.DenoiseRender.test_actual_denoise) ... ok
test_invalid_option (test_render_denoise.DenoiseRender.test_invalid_option) ... ok
test_budget_rejects_before_blender (test_studio_render_budget.StudioRenderBudget.test_budget_rejects_before_blender) ... ok
test_studio_light_and_exact_reuse_limit (test_studio_render_budget.StudioRenderBudget.test_studio_light_and_exact_reuse_limit) ... ok
test_actual_high_angle (test_high_angle_rgb_png.HighAngleRGB.test_actual_high_angle) ... ok
test_rgb_png_no_copy (test_high_angle_rgb_png.HighAngleRGB.test_rgb_png_no_copy) ... ok

----------------------------------------------------------------------
Ran 6 tests in 9.805s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_cpu_denoise_pipeline

```
test_filtered_repeated_pose_and_frame_index (test_cpu_denoise_pipeline.CPUDenoisePipeline.test_filtered_repeated_pose_and_frame_index) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.641s

OK
CPU_MEDIAN 2 REUSED 2 FRAMES 4
5000 IK solves, 3 trials, median seconds: 0.11883496600012222 0.069811073999972 exact parity
```

Scope: targeted regressions and actual integration; not full suite. Benchmark IK only. Main unchanged. Next: Evaluate edge preservation of optional filter and native denoise if available.
