# story checkpoint — 2026-12-27 — continuation 14

Previous verified branch head: 7530a60a2a4729fce5ba1481a83b63db8a173ba06cdfa400fe0738bd5a71f873

## Implementation

support independent dialogue attack and release durations

Optional independent linear trailing fade override during voice track and story movie export, backward-compatible symmetric default and resampling forwarding; each edge capped at half clip. Actual synthetic 16kHz PCM with 5ms attack and 20ms release: samples 0/500/1000/1000/500/0, 3200 voiced and 16000 total, 12-frame H264/AAC story. No real speech/TTS or loudness quality claim.

## Verification

Integrated snapshot: 253 tests run; 252 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

Main and two mobile branches checked before edits. A new mobile AI commit changed PC desktop app and build workflow; no overlapping changes here.

## Next

Add per-cue fade overrides with validated cue indexing, and test supplied speech audio.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

