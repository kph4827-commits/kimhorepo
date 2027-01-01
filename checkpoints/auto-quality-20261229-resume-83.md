# Gate delivery on candidate-cut fraction

Base: 1af2a71eeaaf7b47fe78cbcb951775289a4b78a3446c59036be8fd79f28a92b9

Optional maximum candidate-cut fraction uses actual temporal accumulator output, no second decode. Reject invalid policy before media inspection; threshold boundary covered.

Changed: video_engine/decoded_quality.py, tests/test_delivery_cut_gate.py.

Regression in fetched-source work3: `PYTHONPATH=.:tests python -m unittest test_compare_frame_gate test_compare_pixel_region test_delivery_cut_gate test_delivery_gate test_exact_prefilter test_fused_inspection test_hold_diagnostics test_inspect_rgb_budget test_region_delivery test_seam_rgb_budget test_sparse_seam_conversion`. 19 passed, 0 failed, 0 skipped, exit 0, 3.436s. test_decoded_quality.py excluded because its camera dependency is not fetched. No full checkout.

Combined actual five-branch Blender/FFmpeg test: 1920x1080, 24 FPS H.264, seven output frames at one Cycles sample, original matte-ceramic beveled robot in studio light. Joined packed forward/reverse/forward, duplicate boundaries removed. Three actual renders + four reused frames; 6220800 planned rendered pixel samples vs 14515200 output pixel samples (57.14% planned workload reduction, not measured speedup). Decoded RGB payload 43545600 bytes, all frame pairs active (1.0), candidate cuts 0, longest static pairs 0; encoded bytes 1925962. Peak hand jerk 14333.028 coordinate units/s^3. Second request with relaxed frame guard was a verified cache hit, one renderer invocation, tighter invalid guard rejected. PASS exit 0, 18.562s elapsed. Temporary media removed. Repro integration_tests/smoke_hd_budget_delivery.py on recovery branch, with matching five-branch modules on PYTHONPATH. One-sample 7-frame Full HD smoke demonstrates resolution and delivery only, not production quality, long video, 4K, GPU or measured speedup. Entire repository checkout/tests not available; no paid API and no main edits.

Next: longer Full HD sample; compare sample counts/denoising and measured resource use before claiming higher visual quality.
