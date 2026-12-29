# Join canonical arm clips without duplicate boundary poses

Base: 7a3ca9516d287acef5335126892648b7ee9d72d4e248defcd8beb44772d63947

Join up to 64 clips preserving packed/expanded format and FPS. Remove identical seam poses, reject mismatched FPS/format and discontinuities by default, bound total copies before materialization, allow explicit hard cuts; no IK solves or packed expansion.

Changed: video_engine/arm_ik3d.py, tests/test_join_arm_motion.py.

Regression in fetched-source work2: `PYTHONPATH=.:tests python -m unittest test_bone_variation test_fused_arm_transform test_join_arm_motion test_motion_acceleration test_packed_mirror test_packed_speed test_packed_xyz_reuse test_peak_motion_frames test_sine_easing test_unused_pose_slices`. 20 passed, 0 failed, 0 skipped, exit 0, 0.053s. No full checkout.

Combined actual five-branch Blender/FFmpeg test: 1920x1080, 24 FPS H.264, seven output frames at one Cycles sample, original matte-ceramic beveled robot in studio light. Joined packed forward/reverse/forward, duplicate boundaries removed. Three actual renders + four reused frames; 6220800 planned rendered pixel samples vs 14515200 output pixel samples (57.14% planned workload reduction, not measured speedup). Decoded RGB payload 43545600 bytes, all frame pairs active (1.0), candidate cuts 0, longest static pairs 0; encoded bytes 1925962. Peak hand jerk 14333.028 coordinate units/s^3. Second request with relaxed frame guard was a verified cache hit, one renderer invocation, tighter invalid guard rejected. PASS exit 0, 18.562s elapsed. Temporary media removed. Repro integration_tests/smoke_hd_budget_delivery.py on recovery branch, with matching five-branch modules on PYTHONPATH. One-sample 7-frame Full HD smoke demonstrates resolution and delivery only, not production quality, long video, 4K, GPU or measured speedup. Entire repository checkout/tests not available; no paid API and no main edits.

Next: longer Full HD sample; compare sample counts/denoising and measured resource use before claiming higher visual quality.
