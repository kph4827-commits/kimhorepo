# story checkpoint — 2026-12-28 — continuation 21

Previous verified branch head: c39f3d58c09cb2da73f3099a1d43f95bfc5942d7de4ddc9108de4ffb635e4656

## Implementation

recover AAC duration fix and verify frame-rounded story playback

Recovered unsaved continuation 20 exact mux duration fix (legacy 1s audio 0.896s→1.000s). Add movie-result playback duration and separate expected rounded duration vs nominal cue coverage. Actual 1.1s story with final cue: 8kHz/4fps 5 frames, 1.25s expected and 0ms metadata error; 16kHz/7fps 8 frames, 1.142857s expected and +0.143ms metadata error; both decoded cue coverage and levels pass, zero shortfall. Synthetic tone validation, not speech intelligibility.

## Verification

Integrated snapshot: 329 tests run; 328 passed, 1 optional OpenCV test skipped. Eight new tests beyond continuation 20. Local actual encoding smoke tests completed; temporary media removed. No paid API.

## Scope

Checked all five branches, open issues, PRs, main and three mobile branches. Recovered unsaved continuation 20 for action, quality and story. Separate working branches; no main/mobile merge; expected-parent nonforced ref update. One active automation run-now accepted; four paused tasks manually executed for this request without changing their schedules.

## Next

Add decoded end-padding boundaries and automated audio/video packet-timestamp checks for fractional FPS and terminal dialogue.

