# story checkpoint 129 — 2026-12-31 KST

Base: b0ba401495cb6c6d7653af9a741c1f58701288ccd46a9f7d59c00b4f2385aa2e
Branch: auto/story-20261227-1628

## Implemented / optimization
Fingerprint whole ordered set of artifact identities (size and SHA), not only last replacement. A -> B -> A stops before repeat assembly, preserves prior delivery rejection. Regression shows 2 rendering attempts but only 1 assembly; no erroneous publish. The gate is assumed deterministic for identical input files and configuration.

## Changed files
- video_engine/story_scene_contract.py
- tests/test_story_scene_contract.py

## Actual validation
`PYTHONPATH=tests:. python -m unittest -v test_story_scene_contract test_story_continuity`

36/36 passed, 0 failed, 0 skipped, 0.052s; exit 0. `python -m compileall -q dec31next` exit 0. Focused tests only; unrelated suites and full 1080p/4K, GPU training, real device sync not executed. No paid API. No full production-quality claim. Wall-clock performance before/after not measured; actual workload counts above. Main not modified.

## Next
Test with real skinned assets, motion and VFX; maintain final actual quality gating.
