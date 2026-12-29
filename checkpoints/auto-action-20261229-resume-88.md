# Rotate canonical arm clips around a world-space pivot

Base: a935692f2af7e323e6c2029a77296206dfd147e94620a4436233e9386f860fd3

Rigid rotation around x/y/z, canonical packed/expanded representation preserved without IK. Exact cardinal coefficients, validated coordinate bounds and pivot; bone lengths preserved within floating point tolerance.

Changed: video_engine/arm_ik3d.py, tests/test_rotate_arm.py.

Regression in fetched-source work2: `PYTHONPATH=.:tests python -m unittest test_bone_variation test_fused_arm_transform test_join_arm_motion test_motion_acceleration test_packed_mirror test_packed_speed test_packed_xyz_reuse test_peak_motion_frames test_rotate_arm test_sine_easing test_translate_arm test_unused_pose_slices`. 25 passed, 0 failed, 0 skipped, exit 0, 0.032s. No full repository checkout.

Combined actual five-branch CPU Blender/FFmpeg Full HD comparison: original robot, 1920x1080, 6 frames at 24 FPS H.264, 2 distinct renders + 4 reused per clip. Story recommendation selected 1920x1080 / 2 samples within 37324800 raw RGB and 24883200 pixel samples total. Rotated packed motion 15 degrees about shoulder. Same 4-sample raw encoded reference (not ground truth): raw 2-sample MAE 10.58726, PSNR 21.70251 dB, block luma SSIM .53207; 2-sample bilateral sigma 35 / 16-row MAE 8.21836, PSNR 23.12279 dB, block luma SSIM .58125. Per paired comparison processed 74649600 full decoded RGB bytes, actual PTS max error 0.0ms. Filtered delivery no candidate cuts, longest static pairs 0. Render times 19.145s raw 2-sample, 20.422s filtered 2-sample, 26.630s raw 4-sample; single controlled run, no general speedup claim. Planned rendered pixel samples 8294400 vs 16588800 reference (50% lower), filtering separate cost. Repeat with 64 rows hit cached 16-row filtered artifact. Three render invocations, PASS exit 0, total 71.808s, temporary media removed. Repro integration_tests/smoke_hd_stripe_timing.py with matching five branch modules. Synthetic HD benchmark integration_tests/benchmark_bilateral_stripes.py: 3 repetitions each in fresh process, identical SHA-256 8e739b12e9a70886bc0a6abb44405ecf8ddc83a9accc1b66a6aaebb0862e748d; baseline64 median 1.2321s peak RSS 86848 KiB, LUT64 1.3553s 79532 KiB, LUT16 1.2630s 72912 KiB (~16.05% lower measured peak RSS vs baseline, ~2.51% slower median; memory improvement only, not filter speedup). Short test, not long-form or production-quality result. Free tooling, no GPU/4K, no full checkout, no main edits.

Next: investigate faster channel-wise LUT filtering, longer continuous HD rendering and checked multi-shot assembly.
