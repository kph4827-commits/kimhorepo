# action checkpoint — 2026-12-27 — continuation 16

Previous verified branch head: 1eed5242b679073a2a367059385a84554344b7ea0c6a78ec9330cbd0849d9935

## Implementation

measure stance ankle travel and IK clamps using sprite geometry

Shared leg geometry and foot target functions, pre-camera stance diagnostic with per-foot travel, step maxima and IK clamping. Actual 48-frame 640x360 H264/AAC duel; 24Hz diagnostic at 1280x720 pre-camera supersampling: four feet travel 178.96, 242.68, 16.77 and 374.17 px across stance intervals, 33 clamped stance samples total. This exposes substantial foot sliding; no claim of fixing it or pixel tracking. Contact behavior unchanged.

## Verification

Integrated snapshot: 278 tests run; 277 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Reduce excessive stance root travel using a reach-aware stance correction policy and compare against recorded diagnostic.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

