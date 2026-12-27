# recovery checkpoint — 2026-12-27 — continuation 13

Previous verified branch head: 49217423725ba7b27c37a24e088797fd90ad402faf0941f15a185d99c526e034

## Implementation

support cooperative checkpointed render cancellation

Cancellation before cache creation, between frames and before publication preserves previous output and completed cache; stage output even in nonexclusive mode when callback provided. Real cancellation after 5 of 12 frames retained old output; exclusive restart reused 5 and rendered 7, publishing verified 12-frame H264. Not a forced encoder kill or distributed PC/mobile lock.

## Verification

Integrated snapshot: 241 tests run; 240 passed, 1 optional OpenCV test skipped. Eleven new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Next

Add a validated retry/error classification policy and event-based checkpoint progress callbacks.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

