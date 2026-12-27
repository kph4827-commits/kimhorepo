# action checkpoint — 2026-12-27 — continuation 14

Previous verified branch head: 9fe33fb134e40754317cb3b4d19ecfe4611c3d62b0236a08fe4caf42b1d5b969

## Implementation

add independent looped duel root motion

Optional smooth independent root-beat displacement shared by fighter rendering and contact geometry. Constrain center separation and screen bounds; original default retained. Actual 640x360 H264/AAC 48-frame duel: 241 samples looped, minimum root gap 52 reference pixels, contacts at 0.701834 and 1.061094 seconds. It is a screen-space constraint, not a full foot-plant or body-collision solver.

## Verification

Integrated snapshot: 253 tests run; 252 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

Main and two mobile branches checked before edits. A new mobile AI commit changed PC desktop app and build workflow; no overlapping changes here.

## Next

Implement explicit foot-plant timing and secondary motion with visual quality checks.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

