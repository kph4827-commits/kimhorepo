# Recommend affordable render sample counts

Base: 577522304acbb707fa98fb780300624820c512b3cb5c91a7ede3fd0a57da7644

Derive highest integer sample count fitting fixed timeline total and peak-job pixel-sample budgets without allocating render jobs; reject impossible minimum samples and preserve existing output timing.

Changed: video_engine/story_scene_contract.py, tests/test_sample_recommendation.py.

Regression in fetched-source work5: `PYTHONPATH=.:tests python -m unittest test_auto_scene_budget test_continuous_orbit test_sample_recommendation test_scene_job_budget test_scene_job_minimum test_scene_render_budget test_scene_sample_budget test_total_scene_budget`. 16 passed, 0 failed, 0 skipped, exit 0, 0.012s. No full repository checkout.

Combined actual five-branch CPU Blender/FFmpeg controlled comparison: original translated matte-ceramic beveled robot at 512x288, 5 output frames, 24 FPS H.264. Story recommends 2 samples. Each clip renders 3 distinct poses and reuses 2. Compare two 2-sample candidates against same 8-sample raw encoded reference (not ground truth): raw MAE 10.63805, PSNR 21.72950 dB, block luma SSIM .54993; bilateral sigma 35 MAE 7.94164, PSNR 23.25757 dB, block luma SSIM .61225. 4423680 full RGB bytes processed per paired comparison. Measured renderer wall times raw 2 samples 4.430s, bilateral 2 samples 5.372s, raw 8 samples 7.712s; single run only, no general speedup claim. Planned sample workload 884736 vs 3538944 (75% fewer than 8-sample reference), filter overhead separate. Denoised output delivery zero candidate cuts and longest static pairs zero. Cache hit for repeated filtered request, three distinct render calls. PASS, exit 0, 19.767s total, media deleted. Repro integration_tests/smoke_bilateral_sample_comparison.py with matching source modules. Initial native OIDN attempt failed with enum unavailable; no native filter claims. No production visual-quality, full-HD filtering, 4K, GPU, full repository or long-form claim. Free tooling only, no main modification.

Next: validate edge-aware filtering on controlled longer Full HD motion with multiple repeats; investigate temporal stability and memory scaling.
