# story resume 124 — 2026-12-30 KST

Parent: 36a7f766a20f7f72ac6ff84ebbe20f30034c962016c7083c4a77faa140f9fbe8

## Actual implementation and tests
Propagate Scene.clears into scene and frame contract rows only when nonempty. Optional include_fact_trace stores initial facts once, uses existing requires/updates plus clear deltas instead of repeating full state per scene. JSON round trip replay reconstructs exact final facts and retains frame timing; default legacy contract shape remains unchanged for stories without clears. 33 continuity/scene-contract tests passed; no whole-video export or rendered scene. No runtime/size baseline claim because replay trace is new.

- `PYTHONPATH=tests:. python -m unittest -v test_story_scene_contract test_story_continuity`: exit 0; 33 passed, 0 failed, 0 skipped; 0.083 s.
- `python -m compileall -q video_engine/story_scene_contract.py`: source syntax verified in combined command, exit 0.
- Targeted tests, not whole repository; no physical Android/PC, production-quality 4K/60fps or full AI training validation. Temporary media removed. No paid API.

## Next
Make downstream scene consumers use the optional replay trace for props/appearance state where needed.

Dedicated branch only; no main merge.
