# quality checkpoint — 2026-12-31 KST

- Base: 47b5ab9456e77fa288e513a85257c842e81cb0c110e30d16e3efff9eb82b018a
- Changes: Distinguish brief highlights from persistent overexposure; video_engine/decoded_quality.py, tests/test_decoded_quality.py, video_engine/temporal_quality.py.
- Test: `PYTHONPATH=tests:. python -m unittest -v test_decoded_quality.DecodedQualityTests.test_persistent_highlight_budget_preserves_intentional_single_flash test_decoded_quality.DecodedQualityTests.test_highlight_gate_detects_near_white_pixels_in_one_decode test_decoded_quality.DecodedQualityTests.test_actual_static_span_single_decode_and_delivery test_temporal_quality`
- Exit 0; 9 passed, 0 failed, 0 skipped; unittest 4.474s. Syntax: compileall passed.
- Actual FFmpeg H.264 samples: allowed one-frame intentional flash, rejected two consecutive overexposed frames; each gate only one RGB decode. Existing zero-tolerance default preserved. Full closest TemporalTests included due shared luminance contract.
- Full unrelated suite/high resolution/GPU not run; PC/mobile uncommitted state unavailable; no paid backend.
- Next: Tune scene-specific flash budgets using authored VFX samples and higher resolution. No perceptual/HDR quality guarantee.
