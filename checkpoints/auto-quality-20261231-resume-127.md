# quality checkpoint 127 — 2026-12-31 KST

Base: 3cf7db37670aede0be5e384b47188f110077717ea2ceff5e45ebcd4eb00ff3a7
Branch: auto/quality-20261227-1628

## Implemented
Combined static_run and insufficient_motion can localize only when complete violating spans have enough pair capacity to meet deficit; otherwise conservative full-window repair. Original reasons preserved and final verification required.

## Changed files
- video_engine/decoded_quality.py
- tests/test_decoded_quality.py

## Actual validation
`PYTHONPATH=tests:. python -m unittest -v test_decoded_quality test_temporal_quality`

12/12 passed, 0 failed, 0 skipped, 4.120s; representative actual 12-frame H.264 test; exit 0. `python -m compileall -q jan1dev` succeeded, exit 0.

Focused tests only; unrelated full suites, full 1080p/4K rendering, GPU/model training and device sync not executed. No paid API. Main untouched. Performance before/after not timed except actual rendered frame count where described; module tests verify functionality, not production quality.

## Next
Cross-check localized repair with story and real 3D renderer; full production quality not verified.
