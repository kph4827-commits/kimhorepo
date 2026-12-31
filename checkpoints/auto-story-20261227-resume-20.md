# story checkpoint — 2026-12-27 — continuation 20

Previous verified branch head: c39f3d58c09cb2da73f3099a1d43f95bfc5942d7de4ddc9108de4ffb635e4656

## Implementation

gate audio stream timing and correct AAC tail truncation

Separate audio stream start, metadata duration and decoded shortfall checks, combined with cue level checks. Local experiment: 1s 8kHz audio had 0.896s AAC metadata and 7168 decoded samples with legacy shortest; explicit video duration mux now yields 1.000s metadata and 8192 decoded samples (AAC padding), zero duration delta and shortfall, two cue levels pass. Story-only opt-in explicit duration; legacy behavior preserved for other callers. Synthetic voice test, no intelligibility or content-sync proof.

## Verification

Integrated snapshot: 321 tests run; 320 passed, 1 optional OpenCV test skipped. Ten new tests. Actual local encoding smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Handle non-integer story duration/frame rounding explicitly and verify end-of-story final cue windows at several sample rates/FPS.

