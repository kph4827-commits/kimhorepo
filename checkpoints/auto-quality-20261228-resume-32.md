# Run 32 — quality

Base: e1ace7d89d28964e32184dbf646f7dbf909e54fa3eb65277d30a48e72f8fbbdb

Implemented: Opt-in luminance diagnostics in single-pass decoded MP4 inspection; actual H.264 fixture (5 frames, 3 dark, 2 alternating candidates).

Validation: python -m unittest discover -s tests -v in targeted local snapshot, exit 0, 9 passed, 0 failed/skipped, 1.781s. Full integrated repository regression not run. No paid API or main/mobile changes. Next: integrate tested modules and validate a longer original scene.
