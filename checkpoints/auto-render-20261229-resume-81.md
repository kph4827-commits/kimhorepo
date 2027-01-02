# Add original metallic and matte material presets

Base: c76c901b2a96fbf98df1331dab0a934d4fc4a9d507f62b9385016a97ab32c6d4

New optional surface_style default, metallic or matte_ceramic modifies only existing original character PBR material metallic/roughness parameters. Default behavior unchanged; reuse existing geometry and material nodes instead of generating assets or textures. Metallic preset actually rendered in integrated smoke; matte supported via input validation but not visually rendered this run.

Changed: video_engine/blender_smoke.py, tests/test_render_presets.py.

Targeted and expanded regression: `PYTHONPATH=.:tests python -m unittest -v test_render_presets test_render_geometry_plan test_pixel_sample_budget test_motion_input_compact test_geometry_only_input test_preview_resources test_repeat_render_policy` in isolated fetched-source directory work1, 13 passed, 0 failed, 0 skipped, exit 0, 0.017s. Full repository test suite not run; separate standalone studio render excluded from target selection to avoid duplicate 3D smoke. 

Combined actual five-branch Blender/FFmpeg smoke: `python smoke.py` in integration4, metallic original robot with studio lighting, 128x128, 24 FPS H.264, 4 output frames, 2 rendered + 2 reused, 65536 planned rendered pixel-samples vs 131072 output workload (four-frame comparison), processed RGB bytes 196608, longest static pairs 0, peak hand jerk 57332.113 coordinate units/s^3, one renderer invocation and cache hit on second request. Budget 65535 rejected on cached input before lookup. Delivery pass, exit 0, 4.023s wall time; temporary media removed. Repro script integration_tests/smoke_material_delivery.py on recovery branch; run PYTHONPATH=. after assembling matching branch modules. No production 1080p/4K, GPU, visual comparison or wall-time speedup claim. Free tooling only; main unchanged.

Next: inspect quality and renderer performance at larger scale, integrate free material/animation tools where suitable.
