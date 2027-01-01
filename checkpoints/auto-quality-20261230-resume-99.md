# quality verified checkpoint 99 — 2026-12-30 KST

Base: 50bd20d327459430e2cf31deb6b7ff46a4704310095917636c632192f40abb1c
Branch: auto/quality-20261227-1628
Changed: video_engine/decoded_quality.py, tests/test_waveform_segment_limits.py

Bounded post-resample offsets for candidate and reference, same-file decode reused only when offsets equal. Actual FFmpeg FLAC encode/decode matching WAV window at offset 10 gives RMSE=0; different offsets on same file trigger 2 decodes and fail zero-error gate. Preserves relative segment metrics, reports source offsets. No whole-video/perceptual claim.

Tests in isolated branch snapshot: `PYTHONPATH=.:tests python -m unittest -v test_compare_audio_waveform test_waveform_segments test_waveform_segment_limits test_audio_cue_energy test_stereo_cue_energy` exit 0, 10 passed/0 failed/0 skipped, 3.932s. `python -m compileall -q fourthfive` exit 0; render recompiled after CPU compatibility fix. Full repo suite and unrelated rendering/model inference not run. No paid API. PC/mobile uncommitted state inaccessible. Performance only observed operation counts/small representative fixtures.

Next: Connect to storyboard sample-frame windows and test representative AAC/AV alignment.
