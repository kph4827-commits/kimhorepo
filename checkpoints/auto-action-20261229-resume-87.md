# Translate canonical arm clips without IK reconstruction

Base: 9700c5abb42dea55e48cbe0a385c6442ca6ecb4262bb7521fb19349f82df98d4

Reposition all world-space joints in one validated copy, preserving packed/expanded representation, timings, clamped state and bone lengths within floating-point tolerance, with bound checks. Zero shift preserves canonical coordinates.

Changed: video_engine/arm_ik3d.py, tests/test_translate_arm.py.

Regression in fetched-source work2: `PYTHONPATH=.:tests python -m unittest test_bone_variation test_fused_arm_transform test_join_arm_motion test_motion_acceleration test_packed_mirror test_packed_speed test_packed_xyz_reuse test_peak_motion_frames test_sine_easing test_translate_arm test_unused_pose_slices`. 22 passed, 0 failed, 0 skipped, exit 0, 0.049s. No full repository checkout.

Combined actual five-branch CPU Blender/FFmpeg controlled comparison: original translated matte-ceramic beveled robot at 512x288, 5 output frames, 24 FPS H.264. Story recommends 2 samples. Each clip renders 3 distinct poses and reuses 2. Compare two 2-sample candidates against same 8-sample raw encoded reference (not ground truth): raw MAE 10.63805, PSNR 21.72950 dB, block luma SSIM .54993; bilateral sigma 35 MAE 7.94164, PSNR 23.25757 dB, block luma SSIM .61225. 4423680 full RGB bytes processed per paired comparison. Measured renderer wall times raw 2 samples 4.430s, bilateral 2 samples 5.372s, raw 8 samples 7.712s; single run only, no general speedup claim. Planned sample workload 884736 vs 3538944 (75% fewer than 8-sample reference), filter overhead separate. Denoised output delivery zero candidate cuts and longest static pairs zero. Cache hit for repeated filtered request, three distinct render calls. PASS, exit 0, 19.767s total, media deleted. Repro integration_tests/smoke_bilateral_sample_comparison.py with matching source modules. Initial native OIDN attempt failed with enum unavailable; no native filter claims. No production visual-quality, full-HD filtering, 4K, GPU, full repository or long-form claim. Free tooling only, no main modification.

Next: validate edge-aware filtering on controlled longer Full HD motion with multiple repeats; investigate temporal stability and memory scaling.
