# Recommend scene job frame cap from workload

Base: b5c8570cc48ae5ae4afb4710b2cd74e554fa202e9c9f69c7fdadf95cbd6e17b1

New recommend_scene_job_frame_limit computes integer cap from per-job RGB and pixel-sample bounds without changing authored timing. Tested 9-frame orbit splitting to 4/3/2 frames with offsets 0/4/7 and rejects impossible minimum frame budget.

Changed: video_engine/story_scene_contract.py, tests/test_scene_sample_budget.py.

Targeted and expanded regression: `python -m unittest discover -s tests -v` in isolated fetched-source directory work5, 9 passed, 0 failed, 0 skipped, exit 0, 0.006s. These directories contain selected regression modules and dependencies; full checkout suite not run. 

Combined five-branch actual Blender/FFmpeg smoke: `python smoke.py` in integration3, 4 output frames, 64x64, 24 FPS H.264; 2 rendered and 2 reused frames; planned renderer samples 8192 versus total output samples 16384; repeated-frame comparison uses decoded first two frames as reference, compared RGB payload 98304 bytes, MAE 0.02159; cache hit on second request, one renderer invocation; exit 0, 4.749s measured integration wall time. Test media auto-removed. Reproduction script stored on recovery branch at integration_tests/smoke_budgeted_reuse.py; run with PYTHONPATH=. after assembling the corresponding branch modules. This is controlled reuse/compatibility smoke, not production perceptual-quality or speedup proof. No 1080p/4K or GPU benchmark. No paid APIs. Main unchanged.

Next: validate production-resolution pipeline if appropriate hardware and full checkout are available; expand tests for changed contracts.
