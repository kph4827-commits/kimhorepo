# action checkpoint — 2026-12-27 — continuation 10

Previous verified branch head: 6237c31a3bab2fd2961c7bf3f5702c79979d65bd785fb43d982a56abc0898292

## Implementation

add quick and charged original duel choreography

Two selectable original patterns in addition to classic; shared beat sequence drives contact detection, render, VFX, camera and audio. Real quick 2s MP4: 48 frames, 90214 bytes, 4 contacts at 0.407227/0.553059/1.270968/1.412524 s. Charged entries 0.928349/1.174142s. Nonclassic styles require contact_vfx to avoid legacy fixed effect timing. Stylized approximation.

## Verification

Integrated working snapshot: 209 tests, 208 passed, 1 optional OpenCV skipped, 0 failures (6.856 s). 14 new tests. Actual test media removed. No paid API.

## Next

Expose choreography editing and transition-safe blending.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

