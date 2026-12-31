# Resume checkpoint 87 — 2026-12-29 KST

Parent: `25aeedf25d440b6fa624aeeca5db5a1154adb848170634f679c8b487e6ced03a`

## Implemented
Add camera scale to visual cache key only for non-default values. Validate exact-length 16-bit mono/stereo PCM WAV, H.264 CFR input and output, AAC stream and AV boundaries; atomic publication with no overwrite. Added integration smoke script.

## Verification
- Immediate automation invocation accepted for all five existing tasks; independent manual batch implemented the source changes below. No claim that scheduled background runs already finished.
- Local assembled workspace: 18 targeted/regression tests passed for this role; 124 total (28 render, 29 action, 26 quality, 18 recovery, 23 story). Command: `PYTHONPATH=.:tests python -m unittest <available role test files>`. Legacy quality test_decoded_quality.py omitted because its camera dependency was not available in this partial checkout. Not a complete repository or CI suite.
- Cross-role integration command: `PYTHONPATH=. python integration_tests/smoke_hd_audio_mux.py` after combining five role branches and dependencies. Actual Blender CPU, FFmpeg/ffprobe, 1920x1080 H.264, 24 fps, 12 frames (0.5s), 3 jobs / 2 scenes; 4 rendered frames, 8 reused; cache hits [false,true,false]. Rendered pixel samples 16,588,800 vs 49,766,400 nominal. Assembly 1.031s, AAC mux with video stream copy 1.017s, entire smoke 34.190s. One deterministic nonmusical diagnostic cue at frame 1, 24,000 samples at 48 kHz. AV container start, end and duration offsets each 0 ms; decoded video exact frame fraction 1.0 and timestamps pass. Continuation seam change 0.017307922 / limit 0.12. MP4 3,388,195 bytes. Temporary test video and WAV deleted; no paid API. This is short original-asset smoke, not production quality, perceptual or lip-sync validation.
- Branch-specific modules depend on the combined role source; integration was tested in a manually assembled snapshot, not merged main. No forced pushes or main modifications.

## Next
Extend bounded sample-exact audio cue scheduling to longer multi-scene tests and overlapping cue mixing, check audio content alignment separately from stream-boundary diagnostics, then test cross-role merge/CI.
