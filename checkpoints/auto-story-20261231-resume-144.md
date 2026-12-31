# Story engine checkpoint 144 — 2026-12-31 KST
Parent: 82fdd306b54f7e21056265f45c7389632c8ade816a64c91ae57335ab6fc5cc85
Dedicated branch: auto/story-20261227-1628; no changes to main or other automation branches.
- Added compact scene motion transport, deduplicating clip keys and SHA256 fingerprints and factoring job-local offsets into scene-local descriptors.
- Validated round trip to the existing expanded contract; reject different packed dispatch, malformed descriptors, invalid cast and asset IDs, unused/duplicate catalog entries, invalid frame offset and allocation budget.
- Exact local fixture: 3 scenes, 6 jobs: 2245 to 1040 UTF-8 JSON bytes (53.7% reduction), identical expanded job result. 77 targeted tests passed (0.054 s); compileall passed.
- Uses the existing validated compiler before compression, so transport savings are not a measured CPU/GPU speedup or compiler peak-memory reduction. Transport digest binds dispatch identity but is not a signature; renderer must still verify asset bytes. No GPU hardware execution, no real GLB rendering, no external copied code or paid API.
- Next: enforce presentation asset-specific animation joint/skin channel policy and integration tests with verified real asset metadata when available.
