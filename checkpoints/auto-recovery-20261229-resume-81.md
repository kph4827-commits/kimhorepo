# Bind material styles and rendered budget to cache

Base: acfd8ef7ae352d3656d20edd7e125157d2bc42cdd90f6ff1d05269436b768fb7

Propagate nondefault surface_style into render settings and cache key; default identity unchanged. Validate rendered pixel-sample cap by reuse-aware geometry planning before cache lookup, strip cap from visual identity, and forward it to actual renderer. Invalid capped cache-hit request fails without rerender. Opt-in preflight adds a geometry scan on cache miss for correctness.

Changed: video_engine/render_job_cache.py, tests/test_preview_resource_cache.py, integration_tests/smoke_material_delivery.py.

Targeted and expanded regression: `python -m unittest discover -s tests -v` in isolated fetched-source directory work4, 11 passed, 0 failed, 0 skipped, exit 0, 0.090s. Full repository test suite not run; separate standalone studio render excluded from target selection to avoid duplicate 3D smoke. 

Combined actual five-branch Blender/FFmpeg smoke: `python smoke.py` in integration4, metallic original robot with studio lighting, 128x128, 24 FPS H.264, 4 output frames, 2 rendered + 2 reused, 65536 planned rendered pixel-samples vs 131072 output workload (four-frame comparison), processed RGB bytes 196608, longest static pairs 0, peak hand jerk 57332.113 coordinate units/s^3, one renderer invocation and cache hit on second request. Budget 65535 rejected on cached input before lookup. Delivery pass, exit 0, 4.023s wall time; temporary media removed. Repro script integration_tests/smoke_material_delivery.py on recovery branch; run PYTHONPATH=. after assembling matching branch modules. No production 1080p/4K, GPU, visual comparison or wall-time speedup claim. Free tooling only; main unchanged.

Next: inspect quality and renderer performance at larger scale, integrate free material/animation tools where suitable.
