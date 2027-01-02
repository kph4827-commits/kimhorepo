# render checkpoint — 2026-12-28 — continuation 23

Previous verified branch head: 38f431968c3b2a88f4ca032636db763630958e9088b1eb5a06cd3020ae3654d8

## Implementation

bound preflight frame cache and report ordered scene hashes

Opt-in 0–128MiB immutable RGBA preflight snapshot with strict memory payload budget and file stat identity checks at replay. Per-scene ordered hash, geometry and cached bytes recorded without source paths. Reject streamed vs cached benchmark comparisons, including historical baselines. Actual two-frame 2048-byte cached manifest, three encodes stable, same-mode comparison passed; over-budget and changed source rejected.

## Verification

Integrated snapshot: 346 tests run; 345 passed, 1 optional OpenCV test skipped. Seven new tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add bounded offline benchmark comparison CLI and report source mode; test mixed scene workload and measure cached/raw input timings without conflating them.

