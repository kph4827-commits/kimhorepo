# action checkpoint — 2026-12-28 — continuation 26

Previous verified branch head: b7f6fa3c098ff442f74176289bd1cde417321e96d16cba147798226ab9e19eb9

## Implementation

gate preview contact region visibility with explicit inconclusive verdict

Each sampled frame records all nearby contact zones separately with event identity, projected screen point and visible fraction. Optional minimum visible fraction requires contact sampling and regional metrics; nearest sampled frame must qualify for every contact, omitted/offscreen contacts and absent contacts inconclusive. Measured MAE failures retain precedence. Export smoke CLI exposes policy, existing first-zone key preserved. Synthetic clipped/overlapping contacts and real baseline/selected two-second preview validation. Observed 8 samples/variant and 2/2 verified contacts at 0.8 minimum; max measured region MAE 7.908 and 7.350.

## Verification

Integrated snapshot: 359 tests run; 358 passed, 1 optional OpenCV test skipped, zero failures (58.176 seconds). Three additional test methods and expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add explicit per-contact requested versus decoded timestamp offsets and a maximum gap policy; gate samples with mismatched frame-time metadata.

