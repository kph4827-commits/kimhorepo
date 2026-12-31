# action resume 96 — 2026-12-30

Parent: 1520559a032d49ed11e28ef6e572dcb7444b6d84c6a2e453f2e9b8ed596b0a3b

## Implemented
Use shared scene-local geometry slicing and check motion speed and path length without artificial jumps at scene cuts.

## Verification
- Role regression/unit tests: 35/35 passed; combined isolated role suites: 161/161 passed.
- Combined smoke: 1920×1080 H.264, 48 frames at 24 fps, two distinct scenes and 12 jobs, elapsed 56.55 s. Six exact rendered frames, 42 reused; 10/12 job cache hits. Sample planner chose 2 of target 4 samples under 12,441,600 pixel-sample budget per distinct job.
- Scene-local motion gates passed; all 10 continuation seams passed. Source PCM reads 12,000 versus 24,000 sample frames without read deduplication; provenance verified, audio cache hit. Global waveform similarity 0.8008705; per-scene 0.7887693 and 0.8080145; one 96,000-frame metric scan. Measured A/V start and end offsets 0 ms.
- No paid model/API; temporary diagnostic media discarded. Results are fixture-specific, not a production quality guarantee. Legacy test_decoded_quality.py omitted due to missing camera dependency in partial branch checkout; full repository suite/CI and main merge not performed.

## Next
Extend scene-aware resource budgeting and quality thresholds to longer, nonrepeating motion; run combined CI with full dependencies before production integration.
