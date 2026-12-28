# recovery checkpoint — 2026-12-28 — continuation 25

Previous verified branch head: f1e018dd4d8fc022d6c4be4067fff041ad3544fd834037882fb028fbbf2304da

## Implementation

export filtered retry-history aggregates with recovery rate

Half-open file mtime window (not execution timestamp), count excluded logs, recovered terminal runs divided by retried terminal runs with prior encoder failure; unavailable rate represented as null. Atomic sanitized JSON outside history directory. Synthetic 50% recovery and boundary tests, existing actual retry-log integration tests.

## Verification

Integrated snapshot: 356 tests run; 355 passed, 1 optional OpenCV test skipped, zero failures (59.901 seconds). Four additional test methods plus expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add a bounded read-only history CLI and optional grouped mtime buckets; avoid treating mtime as actual event time.

