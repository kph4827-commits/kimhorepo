# Run 32 — story

Base: e425fe20eead003412fa99484f6c0e426e04f010252cb3a981ea4dbf8fbfd379

Implemented: Frame-grid scene contract with cumulative rounding, half-open scene ranges and nullable dialogue cues. Prior story test snapshot uses quality av_alignment.py test-only overlay.

Validation: python -m unittest discover -s tests -v in targeted local snapshot, exit 0, 7 passed, 0 failed/skipped, 2.998s. Full integrated repository regression not run. No paid API or main/mobile changes. Next: integrate tested modules and validate a longer original scene.
