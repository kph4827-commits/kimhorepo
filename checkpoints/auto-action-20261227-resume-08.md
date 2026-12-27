# action checkpoint — 2026-12-27 — continuation 8

Previous verified branch head: 5e99be95797c1c60fafcbd3eef7b85409d156b130d30cfb1807193402eedb448

## Implementation

scale invariant contact strength effects

Normalized closing velocity at swept circle entry drives glancing/heavy classification, VFX radius and original synthetic effect gain. Actual original 1s duel: 24 frames, 43475 B. Two events 0.588361 s (strength 1.0), 0.737652 s (0.6974). Both heavy under the chosen threshold; synthetic tests distinguish glancing and verify scaled gain. Not physical force.

## Verification

Integrated snapshot: 181 tests, 180 passed, 1 optional OpenCV skipped, 0 failures (5.174 s). Temporary test outputs removed. No paid API.

## Next

Calibrate effect strength on more varied choreography; refine camera shake synchronization.

Separate branch, no main/mobile merge, non-forced ref updates with expected parent.

