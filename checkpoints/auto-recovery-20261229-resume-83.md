# Enforce HD and rendered-frame guards before cache hits

Base: ccf513cd7b0ee7cf1a2964b06b740d78e00ac47c4dc4624c9eca61064c8af1f1

Forward per-job resource caps through batch planning; require both explicit workload budgets for HD. Reuse-aware rendered-frame guard is validated before cache access and excluded from visual identity, allowing different valid limits to reuse same artifact. Tested with matching renderer from render branch.

Changed: video_engine/render_job_cache.py, tests/test_hd_cache_guard.py, integration_tests/smoke_hd_budget_delivery.py.

Regression in fetched-source work4: `PYTHONPATH=.:tests python -m unittest test_bevel_cache test_hd_cache_guard test_packed_batch_limits test_preview_resource_cache test_render_batch_budget test_render_job_cache test_resource_cache test_scene_job_dedup_plan`. 13 passed, 0 failed, 0 skipped, exit 0, 0.221s. No full checkout.

Combined actual five-branch Blender/FFmpeg test: 1920x1080, 24 FPS H.264, seven output frames at one Cycles sample, original matte-ceramic beveled robot in studio light. Joined packed forward/reverse/forward, duplicate boundaries removed. Three actual renders + four reused frames; 6220800 planned rendered pixel samples vs 14515200 output pixel samples (57.14% planned workload reduction, not measured speedup). Decoded RGB payload 43545600 bytes, all frame pairs active (1.0), candidate cuts 0, longest static pairs 0; encoded bytes 1925962. Peak hand jerk 14333.028 coordinate units/s^3. Second request with relaxed frame guard was a verified cache hit, one renderer invocation, tighter invalid guard rejected. PASS exit 0, 18.562s elapsed. Temporary media removed. Repro integration_tests/smoke_hd_budget_delivery.py on recovery branch, with matching five-branch modules on PYTHONPATH. One-sample 7-frame Full HD smoke demonstrates resolution and delivery only, not production quality, long video, 4K, GPU or measured speedup. Entire repository checkout/tests not available; no paid API and no main edits.

Next: longer Full HD sample; compare sample counts/denoising and measured resource use before claiming higher visual quality.
