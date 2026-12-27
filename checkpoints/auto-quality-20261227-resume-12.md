# quality checkpoint — 2026-12-27 — continuation 12

Previous verified branch head: 70216296eb912da218eba8de058d6b1901c5468a403864d9f2698bd2df0ed74a

## Implementation

compare reference frame pixels and timestamps together

Pair ordered (PTS, image) frame references with decoded images and PTS; separate timing, pixel MAE and joint error counters, enforce counts, monotonicity, bounds. Actual 24-frame clip: 0 timing/pixel/joint failures at 1ms/8MAE; max timing error 0.000333ms and worst frame MAE 2.27372. Ordered alignment, not perceptual matching or audio synchronization.

## Verification

Integrated snapshot: 230 tests, 229 passed, 1 optional OpenCV skipped, 0 failures (9.018 s). 10 new tests. Actual test media removed. No paid API.

## Next

Add per-shot report, frame matching diagnostics, audio cue alignment.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

