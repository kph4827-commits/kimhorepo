# quality checkpoint — 2026-12-27 — continuation 10

Previous verified branch head: dccb5bcd0754dbbd7b07e150b4730390f0c500a6421d7499643dc7acb4d3ab65

## Implementation

variable frame rate cadence validation

VFR policy checks monotonic PTS, minimum/maximum gap and count without CFR drift assumptions; mutually exclusive CFR/VFR inspection modes. Real variable-rate five-frame sample: 40–80ms gaps, 0 invalid gaps, pass 20–100ms policy. Gap thresholds are caller-defined, not universal visual-quality measures.

## Verification

Integrated working snapshot: 209 tests, 208 passed, 1 optional OpenCV skipped, 0 failures (6.856 s). 14 new tests. Actual test media removed. No paid API.

## Next

Add audio cue alignment and true timestamp-based reference comparison.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

