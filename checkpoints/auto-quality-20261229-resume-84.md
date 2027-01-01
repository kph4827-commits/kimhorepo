# Stream encoded clip comparisons within RGB workload budgets

Base: c1dce163253d690c031d233cd35cfb09e5307e9a99b8827c64aa9dd6195bbf1c

Compare candidate and encoded reference by frame index with existing pixel/structural metrics; validate dimensions and cap full-frame processed RGB even if a region is selected. Both decoder generators close on rejection. Frame index comparison does not certify timestamp alignment.

Changed: video_engine/decoded_quality.py, tests/test_compare_encoded.py.

Regression in fetched-source work3: `PYTHONPATH=.:tests python -m unittest test_compare_encoded test_compare_frame_gate test_compare_pixel_region test_delivery_cut_gate test_delivery_gate test_exact_prefilter test_fused_inspection test_hold_diagnostics test_inspect_rgb_budget test_region_delivery test_seam_rgb_budget test_sparse_seam_conversion`. 21 passed, 0 failed, 0 skipped, exit 0, 2.714s. test_decoded_quality.py excluded because camera dependency not fetched. No full repository checkout.

Combined actual five-branch CPU Blender/FFmpeg controlled comparison: original translated matte-ceramic beveled robot at 512x288, 5 output frames, 24 FPS H.264. Story recommends 2 samples. Each clip renders 3 distinct poses and reuses 2. Compare two 2-sample candidates against same 8-sample raw encoded reference (not ground truth): raw MAE 10.63805, PSNR 21.72950 dB, block luma SSIM .54993; bilateral sigma 35 MAE 7.94164, PSNR 23.25757 dB, block luma SSIM .61225. 4423680 full RGB bytes processed per paired comparison. Measured renderer wall times raw 2 samples 4.430s, bilateral 2 samples 5.372s, raw 8 samples 7.712s; single run only, no general speedup claim. Planned sample workload 884736 vs 3538944 (75% fewer than 8-sample reference), filter overhead separate. Denoised output delivery zero candidate cuts and longest static pairs zero. Cache hit for repeated filtered request, three distinct render calls. PASS, exit 0, 19.767s total, media deleted. Repro integration_tests/smoke_bilateral_sample_comparison.py with matching source modules. Initial native OIDN attempt failed with enum unavailable; no native filter claims. No production visual-quality, full-HD filtering, 4K, GPU, full repository or long-form claim. Free tooling only, no main modification.

Next: validate edge-aware filtering on controlled longer Full HD motion with multiple repeats; investigate temporal stability and memory scaling.
