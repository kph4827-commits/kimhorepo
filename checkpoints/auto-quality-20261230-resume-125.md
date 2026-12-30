# quality resume 125 — 2026-12-30 KST

Parent: e6fbb46c6ab1645a2cab9b42cea14b33f61d30cd8e28d4b91581b7c10a94ea14

## Implementation and verification
Opt-in static_span_limit 1..256 reports ordered inclusive zero-based static spans, total count, and explicit truncation, without changing default result schema. Repeated reports remain stable while new frames can extend the current interval. Real 8-frame 16x16 H.264 fixture recovers [0,1], [2,3], [4,6] with one decode and freeze gate triggers; truncation and cut/reset behavior tested. No whole-video speed benchmark; no second decode or per-frame storage required.

- `PYTHONPATH=tests:. python -m unittest -v test_temporal_quality test_decoded_quality`: exit 0; 11 passed, 0 failed, 0 skipped; 3.588 seconds.
- Combined source compileall: exit 0. 
- Cross-workstream smoke (local temporary directory, namespace imports from five pinned/edited branch work copies): authored 25-frame storyboard and replayed cleared prop, generated 3 procedural 128x160 PNG character views (not trained AI, not the rendered mesh), 40 visible spark rows / pool 4, original triangular test GLB, CPU Blender 25 frames at 64x64, H.264 24fps, minimum camera margin 0.10003945309510281, FFmpeg cadence passed. Detected static spans [[0,1],[2,6],[7,18],[19,23]]; this is diagnostic, not a final visual quality pass. Actual runtime 4.165s; temporary media removed. No full HD/4K, device or production character animation test.
- Targeted regression only; no whole-repository suite or paid APIs.

## Next
Consume all fully reported intervals in an authored-action repair caller; never treat truncated interval list as complete.

Dedicated branch only; no main merge.
