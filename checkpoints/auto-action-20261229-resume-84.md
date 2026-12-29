# Stream optional motion jerk diagnostic

Base: 0383e155066ec73f681fa7dbf858403f9eb7de3d6fa489ce5f6af7afc2725511

Optional max_jerk detects acceleration-vector change (coordinate units/s^3), reusing velocity stream and only allocating acceleration vectors when requested. Default behavior unchanged. Verified expanded vs packed, precise 41472 bound, peak index and invalid-input handling. It is a diagnostic, not a physical motion correction.

Changed: video_engine/arm_ik3d.py, tests/test_motion_acceleration.py.

Targeted and expanded regression: `python -m unittest discover -s tests -v` in isolated fetched-source directory work2, 14 passed, 0 failed, 0 skipped, exit 0, 0.007s. Full repository test suite not run; separate standalone studio render excluded from target selection to avoid duplicate 3D smoke. 

Combined actual five-branch Blender/FFmpeg smoke: `python smoke.py` in integration4, metallic original robot with studio lighting, 128x128, 24 FPS H.264, 4 output frames, 2 rendered + 2 reused, 65536 planned rendered pixel-samples vs 131072 output workload (four-frame comparison), processed RGB bytes 196608, longest static pairs 0, peak hand jerk 57332.113 coordinate units/s^3, one renderer invocation and cache hit on second request. Budget 65535 rejected on cached input before lookup. Delivery pass, exit 0, 4.023s wall time; temporary media removed. Repro script integration_tests/smoke_material_delivery.py on recovery branch; run PYTHONPATH=. after assembling matching branch modules. No production 1080p/4K, GPU, visual comparison or wall-time speedup claim. Free tooling only; main unchanged.

Next: inspect quality and renderer performance at larger scale, integrate free material/animation tools where suitable.
