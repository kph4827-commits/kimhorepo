# Include bilateral denoise strength in cache identity

Base: 3ba1d5d5d7cc025c71f392817049f5d2ca652e299d4e3c73389a6cf461ecc108

Validate finite optional sigma and reject combined median/bilateral settings before cache access. Canonical float strength controls visual cache identity and forwards to matching renderer; absent setting retains existing keys.

Changed: video_engine/render_job_cache.py, tests/test_bilateral_cache.py, integration_tests/smoke_bilateral_sample_comparison.py.

Regression in fetched-source work4: `PYTHONPATH=.:tests python -m unittest test_bevel_cache test_bilateral_cache test_hd_cache_guard test_packed_batch_limits test_preview_resource_cache test_render_batch_budget test_render_job_cache test_resource_cache test_scene_job_dedup_plan`. 14 passed, 0 failed, 0 skipped, exit 0, 0.043s. No full repository checkout.

Combined actual five-branch CPU Blender/FFmpeg controlled comparison: original translated matte-ceramic beveled robot at 512x288, 5 output frames, 24 FPS H.264. Story recommends 2 samples. Each clip renders 3 distinct poses and reuses 2. Compare two 2-sample candidates against same 8-sample raw encoded reference (not ground truth): raw MAE 10.63805, PSNR 21.72950 dB, block luma SSIM .54993; bilateral sigma 35 MAE 7.94164, PSNR 23.25757 dB, block luma SSIM .61225. 4423680 full RGB bytes processed per paired comparison. Measured renderer wall times raw 2 samples 4.430s, bilateral 2 samples 5.372s, raw 8 samples 7.712s; single run only, no general speedup claim. Planned sample workload 884736 vs 3538944 (75% fewer than 8-sample reference), filter overhead separate. Denoised output delivery zero candidate cuts and longest static pairs zero. Cache hit for repeated filtered request, three distinct render calls. PASS, exit 0, 19.767s total, media deleted. Repro integration_tests/smoke_bilateral_sample_comparison.py with matching source modules. Initial native OIDN attempt failed with enum unavailable; no native filter claims. No production visual-quality, full-HD filtering, 4K, GPU, full repository or long-form claim. Free tooling only, no main modification.

Next: validate edge-aware filtering on controlled longer Full HD motion with multiple repeats; investigate temporal stability and memory scaling.
