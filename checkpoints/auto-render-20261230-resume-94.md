# render resume 94 — 2026-12-30 KST

Parent: 798ffdf7c7b5a6eb11229a99d753999a016d4e6c75cfe616b6a274e1bfbec94f

## Implemented
Recommend one sample count from bounded distinct clips, preserving minimum and exact within-clip reuse; orbit remains full-frame.

## Verification
- Role tests: 35/35 passed, overall 169/169 across isolated role suites. Command: PYTHONPATH=.:tests python -m unittest $(find tests -name 'test_*.py' ! -name 'test_decoded_quality.py' | sort). Exit 0 for each role, 0 failures or skips. Quality additionally fetched unchanged camera/timing/encoding dependencies from its parent and ran PYTHONPATH=.:tests python -m unittest tests/test_decoded_quality.py (3/3, exit 0).
- Combined real Blender/FFmpeg integration: PYTHONPATH=. python smoke.py, 76.296 s, exit 0. 1920x1080 H.264, 48 frames at 24fps, two scenes/12 jobs/3 distinct jobs. 10 distinct frames rendered and 38 reused (79.17% fewer render frame operations vs no reuse, fixture-specific). Job cache hits 9/12. Exact aggregate cold-cache planning 41,472,000 pixel samples, 2 samples of target 4 under same budget (target workload 82,944,000). Motion gates, all 10 continuation seams, waveform gates, source provenance, and mux frame equivalence passed. Measured A/V offsets 0ms. Segment waveform similarities 0.7887693 and 0.8080145. No paid API; temporary diagnostic media removed.
- Story performance benchmark (same 32 scenes, 1024 short cues, 5 batches of 30 calls, median per call): 4.672ms before versus 1.154ms after (75.3% time reduction, results exactly equal). Timing varies by hardware. Not a production quality guarantee.
- Full repository CI and main merge not performed. PC/mobile uncommitted changes not visible. Only role sources, tests, integration smoke and checkpoint changed.

## Next
Extend budget planning to per-scene sample allocation and longer independently moving characters, then run full CI before production integration.
