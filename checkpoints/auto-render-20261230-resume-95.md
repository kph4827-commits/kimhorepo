# render verified checkpoint 95 — 2026-12-30 KST

Base: 2e552bc4ce9eaaa2fba7a919bd948416c74b663761fae1f9402b27a57cd5b75d
Branch: auto/render-20261227-1628

Changed:
- video_engine/blender_smoke.py
- tests/test_motion_batch_samples.py

Optional priority allocation preserves uniform floor and reuses existing geometry plan. Fixture: uniform 49,152 planned pixel-samples -> prioritized 65,536 within 65,536 cap; job samples [2,2] -> [4,2]. This is budget utilization, not a GPU speed or visual improvement claim.

Actual tests (from isolated branch snapshot with relevant dependencies): `PYTHONPATH=.:tests python -m unittest discover -s tests -v` (only fetched nearest regression modules), exit 0, 3 passed, 0 failed, 0 skipped; unittest 0.001s. `python -m compileall -q five` exit 0 across snapshots. Full repository suite and unrelated rendering/model training skipped. No observed GPU usage. Wall-clock performance not benchmarked.

Next: Connect job_samples to render job cache keys and verify one short CPU render; priority choice is not an actual render yet.
