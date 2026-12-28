# action checkpoint — 2026-12-28 — continuation 28

Previous verified branch head: f2af3e57e8fcbffcf78acd11260badb9989f9dc196ced83a1a73ddb54496fbf0

## Implementation

verify decoded original impact audio onset versus preview video contact

Read bounded decoded mono PCM and audio stream start metadata; detect first sustained RMS threshold crossing within +/-80 ms of scripted event. Compare signed audio-script and audio-video offsets, fail observed silence/offset, leave missing metadata, truncated data or overlapping prior effect inconclusive. Preview CLI explicitly enables original impact-only audio check; actual two original duel previews plus synthetic delayed/silent/missing checks. RMS detection is approximate and does not certify mixed soundtrack or perceptual sync. Measured four actual contacts across two previews; maximum absolute script-audio offset 0.032 ms and A/V offset 19.396 ms using the RMS-window approximation; both within 25/45 ms policies.

## Verification

Integrated snapshot: 364 tests run; 363 passed, 1 optional OpenCV test skipped, zero failures (58.957 seconds). Two additional test methods and expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Extend audio diagnostic to calibrated reference-envelope comparison, including close impacts and confidence based on active-window energy separation.

