# Cache bounded bevel settings and integration smoke

Base: c275338c88c4def81bfa725ff36671dc2b8c0eaba64049243509eff774f50986

Validate and include nonzero edge bevel in visual cache identity; preserve zero/default cache key and forward the effective setting. Requires matching renderer module from render branch, as tested in combined sources.

Changed: video_engine/render_job_cache.py, tests/test_bevel_cache.py, integration_tests/smoke_bevel_region_delivery.py.

Targeted regression: all locally fetched tests in work4; PYTHONPATH=.:tests python -m unittest <selected test modules>. 12 passed, 0 failed, 0 skipped, exit 0, 0.054s. Full checkout was not available.

Combined actual five-branch Blender/FFmpeg smoke: 256x256, 24 FPS H.264, original robot, matte ceramic studio lighting and edge bevel 0.06, sine motion, six output frames / three actual rendered frames / three reused; 393216 planned rendered pixel-samples vs 786432 for all frames (50% lower planned sample workload, not measured time reduction); 1179648 decoded RGB bytes, longest static pairs 0, full-frame active fraction 1.0, peak hand jerk 42999.085 coordinate units/s^3, cache hit on second request, one renderer call, overbudget cached request rejected. PASS in 5.861s, temporary media removed. Repro script integration_tests/smoke_bevel_region_delivery.py on recovery branch, run PYTHONPATH=. after assembling five matching branch modules. No production 1080p/4K, GPU, subjective visual comparison, full repository suite or measured speedup claim. Free tools only; main not modified.

Next: compare full-resolution visual quality and resource use with controlled reference renders.
