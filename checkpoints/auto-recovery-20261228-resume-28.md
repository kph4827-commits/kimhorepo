# recovery checkpoint — 2026-12-28 — continuation 28

Previous verified branch head: 3498a536036525fcc5250bbf55569767d8ea04cdbe24ec95abebfda5be1f838c

## Implementation

summarize matched retry-history denominator and observation coverage

Use only common mtime buckets for aggregate recovery-rate comparison; report matched/union bucket fraction, per-snapshot run coverage, retrieved/eligible counts and weighted rates. Missing buckets excluded, zero denominators remain unknown. Real sparse log fixture verifies 1/3 bucket coverage, 2/3 current observed-run coverage and 0.5 recovery-rate delta. No event-time or causal performance claim.

## Verification

Integrated snapshot: 364 tests run; 363 passed, 1 optional OpenCV test skipped, zero failures (58.957 seconds). Two additional test methods and expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add an offline compact trend export with fixed UTC epoch bins and evidence coverage; never interpolate missing buckets.

