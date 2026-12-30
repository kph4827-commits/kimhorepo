# quality resume 123 — 2026-12-30 KST

Parent: 2b79e03ec796ecc4473000ca09f9f5f36b0b584e0ffad3c800deff10c5faaf53

## Implementation and actual verification
Optional inclusive zero-based longest static span (earliest tie, None for no run). Standalone report reuses signed RGB difference storage across frames; 5 differences use one buffer and produce the same baseline aggregate. No new full-video timing measured. Existing report schema unchanged unless include_static_span=True.

- `PYTHONPATH=tests:. python -m unittest -v test_temporal_quality`: exit 0; 5 passed, 0 failed, 0 skipped, 0.139 s.
- Targeted local tests only, not whole-repository suite; no physical Android/PC or 4K/60fps benchmark. Temporary generated artifacts removed. No paid APIs.

## Next
Pass the localized span to selected-job repair diagnostics and measure decoded HD pipeline.

Dedicated branch only; no main merge.
