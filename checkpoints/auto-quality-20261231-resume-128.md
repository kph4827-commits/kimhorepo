# quality checkpoint 128 — 2026-12-31 KST

Base: 801bfeee5bb9c1ca9939c68dde618e8808fada18c9d99d3705dba52da5e78fd7
Branch: auto/quality-20261227-1628

## Implemented / optimization
New explicit max_job_frames=24 default, up to 96, total 768 frames retained. Validate all declared job lengths and total before expensive probes. Actual 28-frame 16x16 H.264 at 24fps remux published with full decoded gate and no re-encoding. 864 declared frames rejected before probe.

## Changed files
- video_engine/decoded_quality.py
- tests/test_decoded_quality.py

## Actual validation
`PYTHONPATH=tests:. python -m unittest -v test_decoded_quality test_temporal_quality`

13/13 passed, 0 failed, 0 skipped, 3.991s; exit 0. `python -m compileall -q dec31next` exit 0. Focused tests only; unrelated suites and full 1080p/4K, GPU training, real device sync not executed. No paid API. No full production-quality claim. Wall-clock performance before/after not measured; actual workload counts above. Main not modified.

## Next
Integrate long preview sequences and larger resolutions, test audio and final commercial quality.
