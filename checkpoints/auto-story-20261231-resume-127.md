# story checkpoint 127 — 2026-12-31 KST

Base: 93040fbc56ad543fc0ff10677d9cdea5e1c40be071b5c01f06642a78220964ca
Branch: auto/story-20261227-1628

## Implemented
Require exact cause and complete violating-span evidence; validate capacity to cover motion deficit before selecting localized recovery; otherwise full-window fallback.

## Changed files
- video_engine/story_scene_contract.py
- tests/test_story_scene_contract.py

## Actual validation
`PYTHONPATH=tests:. python -m unittest -v test_story_scene_contract test_story_continuity`

36/36 passed, 0 failed, 0 skipped, 0.032s; exit 0. `python -m compileall -q jan1dev` succeeded, exit 0.

Focused tests only; unrelated full suites, full 1080p/4K rendering, GPU/model training and device sync not executed. No paid API. Main untouched. Performance before/after not timed except actual rendered frame count where described; module tests verify functionality, not production quality.

## Next
Verify quality-to-story bounded recovery with actual renderer output and character assets; full cross-branch and production render tests pending.
