# quality verified checkpoint 96 — 2026-12-30 KST

Base: f2d6fe02261b98a3c89b7314864fc4045d52ff907549d0ece26a6f509120640a
Branch: auto/quality-20261227-1628

Changed:
- video_engine/decoded_quality.py
- tests/test_waveform_segment_limits.py

Optional location uses argmax in place of max, no additional peak reduction or decode; first tied peak wins, zero error has no location. Actual stereo FFmpeg WAV test at frame 2 channel 1 and frame 8 channel 0; existing metrics unchanged. No encoded video quality claim.

Actual tests in isolated branch snapshot of nearest regression modules: `PYTHONPATH=.:tests python -m unittest discover -s tests -v` exit 0, 5 passed/0 failed/0 skipped, 2.251s (unittest). Syntax: `python -m compileall -q nextfive` exit 0; recovery additionally recompiled after strengthened test. Full suite, training and unrelated rendering/encoding not run. No paid API. Runtime performance not benchmarked; actual tested counts described above. PC/mobile uncommitted state not accessible.

Next: Connect sample locations to scene review and a representative encoded clip; perceptual quality not evaluated.
