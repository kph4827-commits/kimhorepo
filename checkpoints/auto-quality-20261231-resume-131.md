# quality checkpoint — 2026-12-31 KST

- Base: fee5080d6616bf6fffc1c28f139754278685c7cb15e478df0516c5d818cfbb8a
- Changes: video_engine/decoded_quality.py, video_engine/temporal_quality.py, tests/test_decoded_quality.py; Gate excess cumulative highlights and report earliest worst span.
- Test: `PYTHONPATH=tests:. python -m unittest -v test_decoded_quality.DecodedQualityTests.test_highlight_total_budget_and_longest_span_one_decode test_decoded_quality.DecodedQualityTests.test_persistent_highlight_budget_preserves_intentional_single_flash test_decoded_quality.DecodedQualityTests.test_highlight_gate_detects_near_white_pixels_in_one_decode test_decoded_quality.DecodedQualityTests.test_actual_static_span_single_decode_and_delivery`
- Exit 0; 4 passed, 0 failed, 0 skipped; 5.467s; compileall exit 0.
- Actual FFmpeg H.264: two isolated flashes pass run limit 1 but fail total limit 1, pass total 2; earliest longest half-open span (1,2). One RGB decode, constant-size span state. Defaults unchanged.
- Next: Cross-branch rigged scene integration and higher resolution representative delivery. Full unrelated suite/GPU and PC/mobile working tree not checked. No paid backend.
