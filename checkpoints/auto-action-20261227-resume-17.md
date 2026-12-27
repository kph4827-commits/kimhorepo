# action checkpoint — 2026-12-27 — continuation 17

Previous verified branch head: ad7ea369883f358b55a681d5b11a2bf8b638661eabec8748b9eb3e5c747a6ce3

## Implementation

dampen root excursion for reduced stance skating

Opt-in root_damping blends looped roots toward sampled closest-approach anchor, shared by render and contact detection; default unchanged. Actual 48-frame original H264/AAC duel, 24Hz pre-camera geometry diagnostic at 1280x720: horizontal stance travel 812.583 to 50.599px (-93.773%), clamp counts 33 to 31, two contacts retained with changed timing (0.590157 and 1.164872s). This is one test scene; strong 0.8 damping compresses movement, not full foot locking or perceptual quality proof.

## Verification

Integrated snapshot: 290 tests run; 289 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Try adaptive per-stance correction preserving more root travel and compare contact timing, clamp rates and visual motion.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

