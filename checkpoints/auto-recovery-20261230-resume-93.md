# recovery resume 93 — 2026-12-30

Parent: 605dfcc68163ec3ad000b4d880c0f58c011b912a16af4a9408e77466035dd297

## Implemented
Persist and verify canonical mix plan/settings and input fingerprints; allow explicit strict provenance validation and preserve default compatibility.

## Verification
- Role regression/unit tests: 30/30 passed; combined isolated role suites: 161/161 passed.
- Combined smoke: 1920×1080 H.264, 48 frames at 24 fps, two distinct scenes and 12 jobs, elapsed 56.55 s. Six exact rendered frames, 42 reused; 10/12 job cache hits. Sample planner chose 2 of target 4 samples under 12,441,600 pixel-sample budget per distinct job.
- Scene-local motion gates passed; all 10 continuation seams passed. Source PCM reads 12,000 versus 24,000 sample frames without read deduplication; provenance verified, audio cache hit. Global waveform similarity 0.8008705; per-scene 0.7887693 and 0.8080145; one 96,000-frame metric scan. Measured A/V start and end offsets 0 ms.
- No paid model/API; temporary diagnostic media discarded. Results are fixture-specific, not a production quality guarantee. Legacy test_decoded_quality.py omitted due to missing camera dependency in partial branch checkout; full repository suite/CI and main merge not performed.

## Next
Extend scene-aware resource budgeting and quality thresholds to longer, nonrepeating motion; run combined CI with full dependencies before production integration.
