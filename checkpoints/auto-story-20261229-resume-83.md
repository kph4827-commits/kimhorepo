# Preflight total story output workload

Base: ebcfbddd2ad7120cf7119b4c40ba5858117d3e86fdced87663d87540faa03d75

Check total raw RGB and pixel sample workload before visiting scenes/allocating job records, alongside existing per-job budget partition and timing validation. Existing unbounded default calls retain behavior.

Changed: video_engine/story_scene_contract.py, tests/test_total_scene_budget.py.

Regression in fetched-source work5: `PYTHONPATH=.:tests python -m unittest test_auto_scene_budget test_continuous_orbit test_scene_job_budget test_scene_job_minimum test_scene_render_budget test_scene_sample_budget test_total_scene_budget`. 14 passed, 0 failed, 0 skipped, exit 0, 0.006s. No full checkout.

Combined actual five-branch Blender/FFmpeg test: 1920x1080, 24 FPS H.264, seven output frames at one Cycles sample, original matte-ceramic beveled robot in studio light. Joined packed forward/reverse/forward, duplicate boundaries removed. Three actual renders + four reused frames; 6220800 planned rendered pixel samples vs 14515200 output pixel samples (57.14% planned workload reduction, not measured speedup). Decoded RGB payload 43545600 bytes, all frame pairs active (1.0), candidate cuts 0, longest static pairs 0; encoded bytes 1925962. Peak hand jerk 14333.028 coordinate units/s^3. Second request with relaxed frame guard was a verified cache hit, one renderer invocation, tighter invalid guard rejected. PASS exit 0, 18.562s elapsed. Temporary media removed. Repro integration_tests/smoke_hd_budget_delivery.py on recovery branch, with matching five-branch modules on PYTHONPATH. One-sample 7-frame Full HD smoke demonstrates resolution and delivery only, not production quality, long video, 4K, GPU or measured speedup. Entire repository checkout/tests not available; no paid API and no main edits.

Next: longer Full HD sample; compare sample counts/denoising and measured resource use before claiming higher visual quality.
