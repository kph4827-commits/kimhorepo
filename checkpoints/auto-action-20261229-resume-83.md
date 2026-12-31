# Avoid unused packed joint vectors in motion diagnostics

Base: f20720b4b4df405eaddd31c7e4965b9b027908350ddc01be505b4f6d8e73b570

Packed motion speed diagnostics validate all nine coordinates but materialize shoulder/elbow vectors only for requested speed/rig gates. Default tuple/slice allocation reduces three joint vectors per row to one; full joint diagnosis unchanged, malformed unused coordinates still rejected.

Changed: video_engine/arm_ik3d.py, tests/test_packed_speed.py.

Targeted and expanded regression: `python -m unittest discover -s tests -v` in isolated fetched-source directory work2, 12 passed, 0 failed, 0 skipped, exit 0, 0.009s. These directories contain selected regression modules and dependencies; full checkout suite not run. 

Combined five-branch actual Blender/FFmpeg smoke: `python smoke.py` in integration3, 4 output frames, 64x64, 24 FPS H.264; 2 rendered and 2 reused frames; planned renderer samples 8192 versus total output samples 16384; repeated-frame comparison uses decoded first two frames as reference, compared RGB payload 98304 bytes, MAE 0.02159; cache hit on second request, one renderer invocation; exit 0, 4.749s measured integration wall time. Test media auto-removed. Reproduction script stored on recovery branch at integration_tests/smoke_budgeted_reuse.py; run with PYTHONPATH=. after assembling the corresponding branch modules. This is controlled reuse/compatibility smoke, not production perceptual-quality or speedup proof. No 1080p/4K or GPU benchmark. No paid APIs. Main unchanged.

Next: validate production-resolution pipeline if appropriate hardware and full checkout are available; expand tests for changed contracts.
