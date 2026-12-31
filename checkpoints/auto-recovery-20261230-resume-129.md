# recovery resume 129 — 2026-12-30 KST

Parent: fbaddc63e4c23bf40a4c498967d1fe0a64bfe2ca0040ac77bbb998f1e8267043

## Implementation
Opt-in exact-content snapshot resume verifies existing destination without reopening original; invalid destinations are never overwritten.

## Actual local tests
`PYTHONPATH=tests:. python -m unittest discover -s tests -v`

29 tests passed (0.181 s); no paid APIs.

## Cross-workstream smoke
Three 4-frame 1920x1080 H.264 jobs at 24 fps, 12 frames total. Initial frozen middle job rejected; first actual Blender rerender followed by intentional freeze fault also rejected; second actual Blender rerender passed. 8 replacement frames across 2 attempts; 2 unchanged jobs reused each time, 2 verified snapshots reused on second attempt. Pose rows 24 full vs 8 selected. Orbit peak 1.631856 degrees/frame (limit 2). Each assembly: 3 linked jobs, 0 copied bytes, one decode, video stream copy. Final A/V difference 0 ms. Runtime 48.57 s; temporary artifacts removed. Selected scene repair only; short fixture, not production quality or Android/Windows benchmark. Copy fallback tested with simulated link errors; final publication still needs a filesystem supporting hard links. Story nonzero scene offset separately tested after correcting absolute reason matching. Trusted callbacks must keep snapshots independent and immutable.

Dedicated branch only; no main merge. Continue from this checkpoint.
