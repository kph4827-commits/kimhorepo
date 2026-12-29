# Auto-split scene jobs by per-job workload

Base: c19d06866ebc663e25da09aef1846a7df01c36989182eb6d262a540861b66ca6

Derive the frame cap directly from raw RGB/pixel-sample budgets before creating scene jobs; preserve timing, orbit offsets and job-limit validation. Existing calls without budgets retain the previous split policy.

Changed: video_engine/story_scene_contract.py, tests/test_auto_scene_budget.py.

Targeted regression: all locally fetched tests in work5; PYTHONPATH=.:tests python -m unittest <selected test modules>. 12 passed, 0 failed, 0 skipped, exit 0, 0.008s. Full checkout was not available.

Combined actual five-branch Blender/FFmpeg smoke: 256x256, 24 FPS H.264, original robot, matte ceramic studio lighting and edge bevel 0.06, sine motion, six output frames / three actual rendered frames / three reused; 393216 planned rendered pixel-samples vs 786432 for all frames (50% lower planned sample workload, not measured time reduction); 1179648 decoded RGB bytes, longest static pairs 0, full-frame active fraction 1.0, peak hand jerk 42999.085 coordinate units/s^3, cache hit on second request, one renderer call, overbudget cached request rejected. PASS in 5.861s, temporary media removed. Repro script integration_tests/smoke_bevel_region_delivery.py on recovery branch, run PYTHONPATH=. after assembling five matching branch modules. No production 1080p/4K, GPU, subjective visual comparison, full repository suite or measured speedup claim. Free tools only; main not modified.

Next: compare full-resolution visual quality and resource use with controlled reference renders.
