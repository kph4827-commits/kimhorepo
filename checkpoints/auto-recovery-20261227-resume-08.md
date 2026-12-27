# recovery checkpoint — 2026-12-27 — continuation 8

Previous verified branch head: 3cbc6f5f575605e452fe3916f794ab45ac006209c39642a61a2d0804d097ffed

## Implementation

disk budget guard for checkpoint compaction

Conservative local space estimate 2x DB + sidecars + reserve, check DB and temp volumes before compaction. Simulated zero-free-space case safely rejects and retains frame. Real 12-frame cache, one retained: 2789376 B to 249856 B, preflight 39133184 B. Estimate cannot guarantee actual SQLite temp location or concurrent disk usage.

## Verification

Integrated snapshot: 181 tests, 180 passed, 1 optional OpenCV skipped, 0 failures (5.174 s). Temporary test outputs removed. No paid API.

## Next

Extend space checks to output and frame-cache growth; distributed lease still pending.

Separate branch, no main/mobile merge, non-forced ref updates with expected parent.

