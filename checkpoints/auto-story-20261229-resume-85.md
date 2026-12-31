# Choose feasible resolution and sample profile from story budgets

Base: 16d4653faa12de486ad4b8f75b337d43f1dcf8ff1914941d3e30af43823ba3bf

Select caller's first feasible resolution then highest affordable samples; preflight total/peak RGB and pixel-sample workload, preserve timeline/job split, require explicit per-job caps for larger-than-512 dimensions, no job allocation.

Changed: video_engine/story_scene_contract.py, tests/test_render_profile.py.

Regression in fetched-source work5: `PYTHONPATH=.:tests python -m unittest test_auto_scene_budget test_continuous_orbit test_render_profile test_sample_recommendation test_scene_job_budget test_scene_job_minimum test_scene_render_budget test_scene_sample_budget test_total_scene_budget`. 19 passed, 0 failed, 0 skipped, exit 0, 0.006s. No full repository checkout.

Combined actual five-branch CPU Blender/FFmpeg Full HD comparison: original robot, 1920x1080, 6 frames at 24 FPS H.264, 2 distinct renders + 4 reused per clip. Story recommendation selected 1920x1080 / 2 samples within 37324800 raw RGB and 24883200 pixel samples total. Rotated packed motion 15 degrees about shoulder. Same 4-sample raw encoded reference (not ground truth): raw 2-sample MAE 10.58726, PSNR 21.70251 dB, block luma SSIM .53207; 2-sample bilateral sigma 35 / 16-row MAE 8.21836, PSNR 23.12279 dB, block luma SSIM .58125. Per paired comparison processed 74649600 full decoded RGB bytes, actual PTS max error 0.0ms. Filtered delivery no candidate cuts, longest static pairs 0. Render times 19.145s raw 2-sample, 20.422s filtered 2-sample, 26.630s raw 4-sample; single controlled run, no general speedup claim. Planned rendered pixel samples 8294400 vs 16588800 reference (50% lower), filtering separate cost. Repeat with 64 rows hit cached 16-row filtered artifact. Three render invocations, PASS exit 0, total 71.808s, temporary media removed. Repro integration_tests/smoke_hd_stripe_timing.py with matching five branch modules. Synthetic HD benchmark integration_tests/benchmark_bilateral_stripes.py: 3 repetitions each in fresh process, identical SHA-256 8e739b12e9a70886bc0a6abb44405ecf8ddc83a9accc1b66a6aaebb0862e748d; baseline64 median 1.2321s peak RSS 86848 KiB, LUT64 1.3553s 79532 KiB, LUT16 1.2630s 72912 KiB (~16.05% lower measured peak RSS vs baseline, ~2.51% slower median; memory improvement only, not filter speedup). Short test, not long-form or production-quality result. Free tooling, no GPU/4K, no full checkout, no main edits.

Next: investigate faster channel-wise LUT filtering, longer continuous HD rendering and checked multi-shot assembly.
