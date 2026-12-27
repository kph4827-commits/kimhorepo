# quality checkpoint — 2026-12-27 — continuation 14

Previous verified branch head: 014668e00038987a71c78cedb2758f839a85d09c9b48a1249fe5aa6eb203c1c0

## Implementation

add per-shot structural quality gates

Optional nonstandard block-luma SSIM-formula metrics globally and per shot, with separate structural failures, min/mean and empty-shot unknown policy. Actual 24-frame video with MAE gate neutralized: first shot min 0.999490 passed; second min 0.399355 flagged exactly one deliberately altered reference frame; no timing/pixel threshold failures. Not standardized perceptual SSIM.

## Verification

Integrated snapshot: 253 tests run; 252 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

Main and two mobile branches checked before edits. A new mobile AI commit changed PC desktop app and build workflow; no overlapping changes here.

## Next

Add a severity summary and reference-time gap coverage policy with explicit thresholds.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

