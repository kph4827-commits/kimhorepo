# Support explicitly budgeted 1080p CPU preview

Base: ea6a1de3e9162e6012c3594bda5ae1b0bf2934b6a7b1c663574761f5066451de

Permit even dimensions up to 1920 with area limited to 2073600 pixels. Dimensions above 512 require both RGB workload and pixel sample limits, checked before launching Blender. Default resolution and budget behavior retained.

Changed: video_engine/blender_smoke.py, tests/test_hd_preview.py.

Regression in fetched-source work1: `PYTHONPATH=.:tests python -m unittest test_edge_bevel test_geometry_only_input test_hd_preview test_motion_input_compact test_pixel_sample_budget test_preview_resources test_render_geometry_plan test_render_presets test_repeat_render_policy test_studio_render_budget`. 20 passed, 0 failed, 0 skipped, exit 0, 5.414s. No full checkout.

Combined actual five-branch Blender/FFmpeg test: 1920x1080, 24 FPS H.264, seven output frames at one Cycles sample, original matte-ceramic beveled robot in studio light. Joined packed forward/reverse/forward, duplicate boundaries removed. Three actual renders + four reused frames; 6220800 planned rendered pixel samples vs 14515200 output pixel samples (57.14% planned workload reduction, not measured speedup). Decoded RGB payload 43545600 bytes, all frame pairs active (1.0), candidate cuts 0, longest static pairs 0; encoded bytes 1925962. Peak hand jerk 14333.028 coordinate units/s^3. Second request with relaxed frame guard was a verified cache hit, one renderer invocation, tighter invalid guard rejected. PASS exit 0, 18.562s elapsed. Temporary media removed. Repro integration_tests/smoke_hd_budget_delivery.py on recovery branch, with matching five-branch modules on PYTHONPATH. One-sample 7-frame Full HD smoke demonstrates resolution and delivery only, not production quality, long video, 4K, GPU or measured speedup. Entire repository checkout/tests not available; no paid API and no main edits.

Next: longer Full HD sample; compare sample counts/denoising and measured resource use before claiming higher visual quality.
