# Gate unexpected static runs in delivery checks

Base: d2b934baf00d4322e33de80aabeffd40540595ed36329ded9ff39384eb4b1989

New optional max_longest_static_pairs in delivery validation rejects excessive consecutive static pairs using existing one-pass temporal metrics (intentional holds still count if configured). Forward optional max_decoded_rgb_bytes into existing inspection; no extra video decode or metric pass.

Changed: video_engine/decoded_quality.py, tests/test_delivery_gate.py.

Targeted and expanded regression: `PYTHONPATH=.:tests python -m unittest -v test_delivery_gate test_hold_diagnostics test_compare_frame_gate test_compare_pixel_region test_exact_prefilter test_fused_inspection test_inspect_rgb_budget test_seam_rgb_budget test_sparse_seam_conversion` in isolated fetched-source directory work3, 15 passed, 0 failed, 0 skipped, exit 0, 2.875s. Full repository test suite not run; separate standalone studio render excluded from target selection to avoid duplicate 3D smoke. Two actual FFmpeg encode/decode tests included. 

Combined actual five-branch Blender/FFmpeg smoke: `python smoke.py` in integration4, metallic original robot with studio lighting, 128x128, 24 FPS H.264, 4 output frames, 2 rendered + 2 reused, 65536 planned rendered pixel-samples vs 131072 output workload (four-frame comparison), processed RGB bytes 196608, longest static pairs 0, peak hand jerk 57332.113 coordinate units/s^3, one renderer invocation and cache hit on second request. Budget 65535 rejected on cached input before lookup. Delivery pass, exit 0, 4.023s wall time; temporary media removed. Repro script integration_tests/smoke_material_delivery.py on recovery branch; run PYTHONPATH=. after assembling matching branch modules. No production 1080p/4K, GPU, visual comparison or wall-time speedup claim. Free tooling only; main unchanged.

Next: inspect quality and renderer performance at larger scale, integrate free material/animation tools where suitable.
