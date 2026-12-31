# Run 34 — story

Base: 2eab20bf0977908054c5c16e32b8650444190250f7a6cff1c163ffc7e3412d1a

Implemented: Minimum render job size and scene-relative ranges; rebalance short tail instead of single-frame job.

Local targeted snapshot: python -m unittest discover -s tests -v; exit 0, 9 passed, 0 failed/skipped, 2.239s. Overlay integration two tests passed, 13.491s. Two 8-frame 160x96 clips joined to 16-frame H264 at 24fps, 7463 bytes, 0 dark frames, no bad cadence gaps, seam normalized RGB change 0.00716376 (limit 0.08). Temporary artifacts deleted; no audio. Story snapshot has quality av_alignment.py test-only overlay. No full merged repository regression, main/mobile changes, or paid API. Next: longer scene and controlled camera/lighting and production pipeline integration.
