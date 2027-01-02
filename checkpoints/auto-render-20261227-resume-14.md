# render checkpoint — 2026-12-27 — continuation 14

Previous verified branch head: b3809ef79ff7a3fcfd1c44d914b816b483c65b58e2a936b943818a4b69c3b871

## Implementation

gate cross-run scene encoding regressions

Compare named scene/profile report pairs with matching environment metadata, dimensions, FPS, repetitions, frame counts and frame hash. Fractional duration/size and absolute RGB MSE tolerances; reject incompatible inputs. Actual 16 encodes across 2 runs, 2 scenes, 2 profiles and 2 repetitions: four comparisons passed at 50% time tolerance, size/MSE unchanged; deliberately doubled time detected. Wall-time includes rendering/startup; matching metadata is not hardware/load equivalence.

## Verification

Integrated snapshot: 253 tests run; 252 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

Main and two mobile branches checked before edits. A new mobile AI commit changed PC desktop app and build workflow; no overlapping changes here.

## Next

Measure host load/CPU affinity and add historical median baseline selection.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

