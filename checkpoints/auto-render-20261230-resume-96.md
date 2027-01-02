# render verified checkpoint 96 — 2026-12-30 KST

Base: f9c9ce88516121db5853ea5d8a48b49409781f4152b83fa047502a4c78b73326
Branch: auto/render-20261227-1628

Changed:
- video_engine/blender_smoke.py
- tests/test_motion_batch_samples.py

Optional job_options carry selected samples, camera, exact rendered-frame and pixel-sample cap, and correct reuse policy. 64x64 two-frame static CPU render actually passed with 3 samples, 1 unique render, 1 reused frame, 12,288 planned rendered pixel-samples (vs 24,576 without reuse); orbit options do not reuse frames. Batch planned total 20,480. No visual fidelity benchmark or encoding.

Actual tests in isolated branch snapshot of nearest regression modules: `PYTHONPATH=.:tests python -m unittest discover -s tests -v` exit 0, 6 passed/0 failed/0 skipped, 2.627s (unittest). Syntax: `python -m compileall -q nextfive` exit 0; recovery additionally recompiled after strengthened test. Full suite, training and unrelated rendering/encoding not run. No paid API. Runtime performance not benchmarked; actual tested counts described above. PC/mobile uncommitted state not accessible.

Next: Pass job_options to the orchestration cache adapter through versioned interface; verify a moving and orbit sample when directly relevant.
