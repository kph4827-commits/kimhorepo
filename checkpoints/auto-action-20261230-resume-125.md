# action resume 125 — 2026-12-30 KST

Parent: f44fbc50f05845223d6db17ed176f7b2984581b171933f017bc3b69d3a190617

## Implementation
Optional selected-job pose bound checks retain absolute timeline coverage and skip unselected payload scans. Unselected payloads are not certified.

## Actual local tests
`PYTHONPATH=tests:. python -m unittest discover -s tests -v`

29 tests passed (0.187 s); no paid APIs.

## Cross-workstream smoke
Three 4-frame 1920x1080 H.264 jobs at 24 fps, 12 frames total. Initial frozen middle job rejected; first actual Blender rerender followed by intentional freeze fault also rejected; second actual Blender rerender passed. 8 replacement frames across 2 attempts; 2 unchanged jobs reused each time, 2 verified snapshots reused on second attempt. Pose rows 24 full vs 8 selected. Orbit peak 1.631856 degrees/frame (limit 2). Each assembly: 3 linked jobs, 0 copied bytes, one decode, video stream copy. Final A/V difference 0 ms. Runtime 48.57 s; temporary artifacts removed. Selected scene repair only; short fixture, not production quality or Android/Windows benchmark. Copy fallback tested with simulated link errors; final publication still needs a filesystem supporting hard links. Story nonzero scene offset separately tested after correcting absolute reason matching. Trusted callbacks must keep snapshots independent and immutable.

Dedicated branch only; no main merge. Continue from this checkpoint.
