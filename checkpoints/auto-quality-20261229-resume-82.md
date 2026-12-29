# Validate minimum motion in named regions

Base: 9eeef4cecf76f5ff37868295fdb60c58d550118c1b89b68cf72c39566d27fae6

Optional named region activity gates use the existing fused RGB decode; no extra decode. Inactive region is identified in delivery reasons, invalid policies reject before inspection.

Changed: video_engine/decoded_quality.py, tests/test_region_delivery.py.

Targeted regression: all locally fetched tests in work3 except test_decoded_quality.py (unfetched camera dependency); PYTHONPATH=.:tests python -m unittest <selected test modules>. 17 passed, 0 failed, 0 skipped, exit 0, 2.141s. Initial mock iterator cleanup error corrected in test, rerun passed. Full checkout was not available.

Combined actual five-branch Blender/FFmpeg smoke: 256x256, 24 FPS H.264, original robot, matte ceramic studio lighting and edge bevel 0.06, sine motion, six output frames / three actual rendered frames / three reused; 393216 planned rendered pixel-samples vs 786432 for all frames (50% lower planned sample workload, not measured time reduction); 1179648 decoded RGB bytes, longest static pairs 0, full-frame active fraction 1.0, peak hand jerk 42999.085 coordinate units/s^3, cache hit on second request, one renderer call, overbudget cached request rejected. PASS in 5.861s, temporary media removed. Repro script integration_tests/smoke_bevel_region_delivery.py on recovery branch, run PYTHONPATH=. after assembling five matching branch modules. No production 1080p/4K, GPU, subjective visual comparison, full repository suite or measured speedup claim. Free tools only; main not modified.

Next: compare full-resolution visual quality and resource use with controlled reference renders.
