# story verified checkpoint 95 — 2026-12-30 KST

Base: 9389838e3670940623cc1b288e619980fdd84352115458c5aa609f1ad4a73772
Branch: auto/story-20261227-1628

Changed:
- video_engine/story_scene_contract.py
- tests/test_scene_audio_sweep.py

Shared interval sweep used by global and optional per-scene mixing metadata; no per-sample arrays and no duplicate global sweep. Fixture scene covered samples 3000/2000/0, silent 1000/2000/4000, inputs sum 7000. No actual audio rendering claim.

Actual tests (from isolated branch snapshot with relevant dependencies): `PYTHONPATH=.:tests python -m unittest discover -s tests -v` (only fetched nearest regression modules), exit 0, 9 passed, 0 failed, 0 skipped; unittest 0.001s. `python -m compileall -q five` exit 0 across snapshots. Full repository suite and unrelated rendering/model training skipped. No observed GPU usage. Wall-clock performance not benchmarked.

Next: Feed per-scene overlap and silence metrics to timeline review policy; representative production audio integration outstanding.
