# Slice canonical arm motion without unused pose expansion

Base: 925bc279ec662f343dfac62da23ee47d858363013fe626d346af9253cfad63e7

Validate source contract metadata/count and selected window bounds, copy/validate only selected poses, preserve packed/expanded format and FPS without extra IK solves. Unselected pose data is deliberately not validated.

Changed: video_engine/arm_ik3d.py, tests/test_slice_arm_motion.py.

Regression in fetched-source work2: `PYTHONPATH=.:tests python -m unittest test_bone_variation test_fused_arm_transform test_join_arm_motion test_motion_acceleration test_packed_mirror test_packed_speed test_packed_xyz_reuse test_peak_motion_frames test_rotate_arm test_sine_easing test_slice_arm_motion test_translate_arm test_unused_pose_slices`. 27 passed, 0 failed, 0 skipped, exit 0, 0.017s. No full repository checkout.

Actual combined five-branch 1920x1080 H.264 at 24 FPS, twelve output frames across three 4-frame render jobs and two scenes (wide, medium). Selected matching packed motion slices, same-scene continuation at frame 4, deliberate scene boundary at frame 8. Cache hits [false,true,false]; 2 renderer invocations, two distinct frames each, 4 rendered + 8 reused (66.67% lower planned rendered frames/pixel samples: 16588800 vs 49766400). Wide render 15.545s, medium 14.446s. FFmpeg stream-copy assembly 1.182s, output 3585879 bytes, output actual frame count and CFR passed, one fused delivery decode processed 74649600 RGB bytes. Continuation seam frame 4 normalized change .020204225 < .12, candidate cuts 0, delivery passed. Total 32.194s, exit 0. Initial integration harness failed accessing optional planned_rendered_pixel_samples field; corrected by supplying matching resource guard, rerun passed. All generated media deleted. Repro integration_tests/smoke_hd_scene_assembly.py on recovery branch using matching modules. Synthetic benchmark integration_tests/benchmark_bilateral_channel_lut.py: deterministic 1920x1080 RGB, 3 repetitions per variant in fresh process, identical hash 8e739b12e9a70886bc0a6abb44405ecf8ddc83a9accc1b66a6aaebb0862e748d. Previous generic LUT16 median 1.2122s peak RSS 73004 KiB; direct-channel LUT16 median .2705s peak RSS 73472 KiB (77.69% shorter measured filter median, ~0.64% higher peak RSS). Single synthetic workload, not general render speed guarantee. No 4K/long form/production quality or full repository test claim. Free tools; main unchanged.

Next: test longer multi-scene delivery; extend verified assembly to separately validated audio and transition handling without losing CFR.
