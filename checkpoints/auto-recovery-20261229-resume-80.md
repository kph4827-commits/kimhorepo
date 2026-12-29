# Preflight total batch pixel samples

Base: c7d44ebbb59654aad2b7129c7b9d5ced0508109cc722f4cfaaad6cd8b83cf371

New max_total_pixel_samples preflight shared by planning, materialization and cache inspection; counts every requested output frame (including cache hits), rejects excess before packed motion expansion or renderer invocation. Test rejected 16383 for 4 x 64x64 x 1 sample and accepted 16384.

Changed: video_engine/render_job_cache.py, tests/test_render_batch_budget.py, integration_tests/smoke_budgeted_reuse.py.

Targeted and expanded regression: `python -m unittest discover -s tests -v` in isolated fetched-source directory work4, 10 passed, 0 failed, 0 skipped, exit 0, 0.084s. These directories contain selected regression modules and dependencies; full checkout suite not run. 

Combined five-branch actual Blender/FFmpeg smoke: `python smoke.py` in integration3, 4 output frames, 64x64, 24 FPS H.264; 2 rendered and 2 reused frames; planned renderer samples 8192 versus total output samples 16384; repeated-frame comparison uses decoded first two frames as reference, compared RGB payload 98304 bytes, MAE 0.02159; cache hit on second request, one renderer invocation; exit 0, 4.749s measured integration wall time. Test media auto-removed. Reproduction script stored on recovery branch at integration_tests/smoke_budgeted_reuse.py; run with PYTHONPATH=. after assembling the corresponding branch modules. This is controlled reuse/compatibility smoke, not production perceptual-quality or speedup proof. No 1080p/4K or GPU benchmark. No paid APIs. Main unchanged.

Next: validate production-resolution pipeline if appropriate hardware and full checkout are available; expand tests for changed contracts.
