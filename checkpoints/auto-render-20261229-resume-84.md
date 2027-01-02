# Add bounded edge-aware CPU bilateral denoising

Base: 15ce48f8b2bdac82af64d9fb7a1c2c08a97837667df99964d342132b1323c0e0

Optional bilateral_sigma selects 3x3 RGB filter with bounded 64-row working stripes and alpha preservation. Filter each private PNG inode once; keep hard-linked repeated frames shared, reject combined median/bilateral policies. Native OpenImageDenoise was initially attempted and failed in Blender 4.3.2 build (enum unavailable); unsupported path removed and portable NumPy/Pillow implementation tested.

Changed: video_engine/blender_smoke.py, tests/test_bilateral_denoise.py.

Regression in fetched-source work1: `PYTHONPATH=.:tests python -m unittest test_bilateral_denoise test_edge_bevel test_geometry_only_input test_hd_preview test_motion_input_compact test_pixel_sample_budget test_preview_resources test_render_geometry_plan test_render_presets test_repeat_render_policy test_studio_render_budget`. 23 passed, 0 failed, 0 skipped, exit 0, 4.734s. No full repository checkout.

Combined actual five-branch CPU Blender/FFmpeg controlled comparison: original translated matte-ceramic beveled robot at 512x288, 5 output frames, 24 FPS H.264. Story recommends 2 samples. Each clip renders 3 distinct poses and reuses 2. Compare two 2-sample candidates against same 8-sample raw encoded reference (not ground truth): raw MAE 10.63805, PSNR 21.72950 dB, block luma SSIM .54993; bilateral sigma 35 MAE 7.94164, PSNR 23.25757 dB, block luma SSIM .61225. 4423680 full RGB bytes processed per paired comparison. Measured renderer wall times raw 2 samples 4.430s, bilateral 2 samples 5.372s, raw 8 samples 7.712s; single run only, no general speedup claim. Planned sample workload 884736 vs 3538944 (75% fewer than 8-sample reference), filter overhead separate. Denoised output delivery zero candidate cuts and longest static pairs zero. Cache hit for repeated filtered request, three distinct render calls. PASS, exit 0, 19.767s total, media deleted. Repro integration_tests/smoke_bilateral_sample_comparison.py with matching source modules. Initial native OIDN attempt failed with enum unavailable; no native filter claims. No production visual-quality, full-HD filtering, 4K, GPU, full repository or long-form claim. Free tooling only, no main modification.

Next: validate edge-aware filtering on controlled longer Full HD motion with multiple repeats; investigate temporal stability and memory scaling.
