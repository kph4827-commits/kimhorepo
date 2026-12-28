# render checkpoint — 2026-12-28 — continuation 24

Previous verified branch head: 87b4d6fe07cc29518cfd7f1ffdd3848bba526538608fe0efeec7e62eb3a56f7b

## Implementation

compare mixed-scene benchmark files offline with bounded inputs

Offline CLI consumes local benchmark reports <=16MiB, matching environment, input identity and cache mode, configurable regression thresholds, atomic output and explicit exit status. Actual 2 scenes (16x16 2 frames, 32x16 3 frames) three repeats each, same file comparison pass; injected doubled bytes in scene a flagged only a, b pass. Incompatible cache mode rejected without replacing prior report.

## Verification

Integrated snapshot: 352 tests run; 351 passed, 1 optional OpenCV test skipped. Six new tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add multi-profile comparative benchmark ranking with explicit uncertainty and actual two-profile encoding fixture; keep input modes isolated.

