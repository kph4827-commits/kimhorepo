# Preflight all scene chunks before job allocation

Base: 6fd755bf365142d5c7f3233007b00567e429cd2f240922085f0e9d30b3b624f9

Preflight all scene spans and job counts before constructing any job IDs or records; retain chunk splits and timing. Late invalid timeline or job count rejects with zero job-ID calls; successful paths use small bounded per-scene tuples.

Changed: video_engine/story_scene_contract.py, tests/test_scene_job_budget.py.

Targeted and expanded regression: `python -m unittest discover -s tests -v` in isolated fetched-source directory work5, 10 passed, 0 failed, 0 skipped, exit 0, 0.004s. Full repository test suite not run; separate standalone studio render excluded from target selection to avoid duplicate 3D smoke. 

Combined actual five-branch Blender/FFmpeg smoke: `python smoke.py` in integration4, metallic original robot with studio lighting, 128x128, 24 FPS H.264, 4 output frames, 2 rendered + 2 reused, 65536 planned rendered pixel-samples vs 131072 output workload (four-frame comparison), processed RGB bytes 196608, longest static pairs 0, peak hand jerk 57332.113 coordinate units/s^3, one renderer invocation and cache hit on second request. Budget 65535 rejected on cached input before lookup. Delivery pass, exit 0, 4.023s wall time; temporary media removed. Repro script integration_tests/smoke_material_delivery.py on recovery branch; run PYTHONPATH=. after assembling matching branch modules. No production 1080p/4K, GPU, visual comparison or wall-time speedup claim. Free tooling only; main unchanged.

Next: inspect quality and renderer performance at larger scale, integrate free material/animation tools where suitable.
