# quality resume 122 — 2026-12-30 KST

Parent: 118a8807ea5a381c76f652436de5f3e1ecca674e5879afbbde38e27c82d2c1fe

## Implementation
Hard-link staging with bounded cross-device/permission copy fallback, staging counters, unchanged one-decode delivery and no-overwrite publication.

## Actual local tests
`PYTHONPATH=tests:. python -m unittest discover -s tests -v`

28 tests passed (3.846 s); no paid APIs.

## Cross-workstream smoke
Three 4-frame 1920x1080 H.264 jobs at 24 fps, 12 frames total. Initial frozen middle job rejected; first actual Blender rerender followed by intentional freeze fault also rejected; second actual Blender rerender passed. 8 replacement frames across 2 attempts; 2 unchanged jobs reused each time, 2 verified snapshots reused on second attempt. Pose rows 24 full vs 8 selected. Orbit peak 1.631856 degrees/frame (limit 2). Each assembly: 3 linked jobs, 0 copied bytes, one decode, video stream copy. Final A/V difference 0 ms. Runtime 48.57 s; temporary artifacts removed. Selected scene repair only; short fixture, not production quality or Android/Windows benchmark. Copy fallback tested with simulated link errors; final publication still needs a filesystem supporting hard links. Story nonzero scene offset separately tested after correcting absolute reason matching. Trusted callbacks must keep snapshots independent and immutable.

Dedicated branch only; no main merge. Continue from this checkpoint.
