# story checkpoint 131 — 2026-12-31 KST

Base: 7d1c46ac88057f1cb59edfc698fad92be071a5d1a22b42155b98a1891c13bd97
Branch: auto/story-20261227-1628

## Implemented / optimization
Opt-in balanced chunks preserve count, exact frame timeline, scene cuts, existing cap and minimum frame limit. Actual 25-frame scene split 23+2 -> 13+12; peak job frame load -43.5%, orbit offsets correct and subsequent unchanged scene keys identical. Default unchanged. No wall-clock claim.

## Changed files
- video_engine/story_scene_contract.py
- tests/test_story_scene_contract.py

## Actual validation
`PYTHONPATH=tests:. python -m unittest -v test_story_scene_contract test_story_frame_contract test_story_continuity`

39/39 passed, 0 failed, 0 skipped; 0.050s; exit 0. `python -m compileall -q dec31third` succeeded before tests. Focused regression only; unrelated suites, GPU training, 1080p/4K, real PC/mobile sync not tested. No paid APIs. Before/after wall clock not measured; workload counts above.

## Next
Validate balanced chunks with actual animated render and assembly; measure end-to-end throughput on PC/mobile.
