# action resume 128 — 2026-12-30 KST

Parent: 3b9c610fb46e59005e1fd42a22decfe2886e94ac4aa9608cbac7404050c6b6ef

## Implementation and verification
Explicit max_window_frames up to 96 for contact sampling, particle bounds, and shot bounds. Preserve prior absolute 49152 particle rows and total shot-frame cap. Index event/frame overlap once, preserving event order; 48-frame fixture with 3 four-frame events uses 12 candidate event/frame pairs rather than 72 checks in legacy 24+24 scans, same sampled rows and shot bounds; one vs two windows remains distinct metadata. First test failed only because it compared window-count metadata; corrected assertion and reran 28/28. Articulated pose-bound job cap remains 24.

- `PYTHONPATH=tests:. python -m unittest -v test_segmented_hand_contacts`: exit 0; 28 passed, 0 failed, 0 skipped; 0.110 seconds.
- Combined source compileall: exit 0. 
- Cross-workstream smoke (local temporary directory, namespace imports from five pinned/edited branch work copies): authored 25-frame storyboard and replayed cleared prop, generated 3 procedural 128x160 PNG character views (not trained AI, not the rendered mesh), 40 visible spark rows / pool 4, original triangular test GLB, CPU Blender 25 frames at 64x64, H.264 24fps, minimum camera margin 0.10003945309510281, FFmpeg cadence passed. Detected static spans [[0,1],[2,6],[7,18],[19,23]]; this is diagnostic, not a final visual quality pass. Actual runtime 4.165s; temporary media removed. No full HD/4K, device or production character animation test.
- Targeted regression only; no whole-repository suite or paid APIs.

## Next
Extend aligned pose/skin bounds planning and verify long animated rigs; keep render particle cap of 128 per frame.

Dedicated branch only; no main merge.
