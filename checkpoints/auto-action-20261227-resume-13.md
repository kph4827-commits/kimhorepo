# action checkpoint — 2026-12-27 — continuation 13

Previous verified branch head: 9cbdbb42715f17d65d3d68d904ba66a372c13113909d889ee351e9adfca3bd86

## Implementation

support independently choreographed duel characters

DuelPair provides distinct reach, posture and guard curves; contact simulation and drawing use shared pose states, and impact sound follows computed contact times. Actual original procedural 640×360 H264/AAC duel: 48 frames, 2 seconds, contacts at 0.730296 and 1.013976 seconds.

## Verification

Integrated snapshot: 241 tests run; 240 passed, 1 optional OpenCV test skipped. Eleven new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Next

Add independent footwork/root movement and avoid invalid character interpenetration.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

