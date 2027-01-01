# Bound reference comparison RGB workload

Base: 03a465579c5601f5cc256c1c2ae115e0f4ad1f0ab00df88459251545660ace9e

New optional max_compared_rgb_bytes caps reference + decoded ROI payload processed by metric computations; reports compared_rgb_bytes. 3 pairs at 2x2 RGB consume 72 bytes and reject 71. A decoder/reference may produce one extra pair for detecting overflow; not a memory or decode bound.

Changed: video_engine/decoded_quality.py, tests/test_compare_pixel_region.py.

Targeted and expanded regression: `PYTHONPATH=.:tests python -m unittest -v test_compare_frame_gate test_compare_pixel_region test_exact_prefilter test_fused_inspection test_inspect_rgb_budget test_seam_rgb_budget test_sparse_seam_conversion` in isolated fetched-source directory work3, 11 passed, 0 failed, 0 skipped, exit 0, 1.241s. These directories contain selected regression modules and dependencies; full checkout suite not run. Real H.264 encode/decode included. 

Combined five-branch actual Blender/FFmpeg smoke: `python smoke.py` in integration3, 4 output frames, 64x64, 24 FPS H.264; 2 rendered and 2 reused frames; planned renderer samples 8192 versus total output samples 16384; repeated-frame comparison uses decoded first two frames as reference, compared RGB payload 98304 bytes, MAE 0.02159; cache hit on second request, one renderer invocation; exit 0, 4.749s measured integration wall time. Test media auto-removed. Reproduction script stored on recovery branch at integration_tests/smoke_budgeted_reuse.py; run with PYTHONPATH=. after assembling the corresponding branch modules. This is controlled reuse/compatibility smoke, not production perceptual-quality or speedup proof. No 1080p/4K or GPU benchmark. No paid APIs. Main unchanged.

Next: validate production-resolution pipeline if appropriate hardware and full checkout are available; expand tests for changed contracts.
