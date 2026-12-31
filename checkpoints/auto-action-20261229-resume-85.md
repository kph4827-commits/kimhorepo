# Add sine easing and exact interpolation boundaries

Base: 3353ffc140819d0b81ac0fc379ae4ddf4a2662f0327b4981505aa225c001a183

Directly return validated exact endpoint vectors to avoid floating-point cancellation and enable recurring-target reuse. Sine easing is accepted by uniform, timed and moving-shoulder contracts, including per-segment selection.

Changed: video_engine/arm_ik3d.py, tests/test_sine_easing.py.

Targeted regression: all locally fetched tests in work2; PYTHONPATH=.:tests python -m unittest <selected test modules>. 17 passed, 0 failed, 0 skipped, exit 0, 0.014s. Full checkout was not available.

Combined actual five-branch Blender/FFmpeg smoke: 256x256, 24 FPS H.264, original robot, matte ceramic studio lighting and edge bevel 0.06, sine motion, six output frames / three actual rendered frames / three reused; 393216 planned rendered pixel-samples vs 786432 for all frames (50% lower planned sample workload, not measured time reduction); 1179648 decoded RGB bytes, longest static pairs 0, full-frame active fraction 1.0, peak hand jerk 42999.085 coordinate units/s^3, cache hit on second request, one renderer call, overbudget cached request rejected. PASS in 5.861s, temporary media removed. Repro script integration_tests/smoke_bevel_region_delivery.py on recovery branch, run PYTHONPATH=. after assembling five matching branch modules. No production 1080p/4K, GPU, subjective visual comparison, full repository suite or measured speedup claim. Free tools only; main not modified.

Next: compare full-resolution visual quality and resource use with controlled reference renders.
