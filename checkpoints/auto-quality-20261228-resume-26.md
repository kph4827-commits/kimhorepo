# quality checkpoint — 2026-12-28 — continuation 26

Previous verified branch head: 2e6772a7d819569fb80b88c3b4321eb192a1353a1df074c885d77322804863b2

## Implementation

discover deterministic quality batch pairs without silent omissions

Bounded nonrecursive JSON discovery across two local disjoint directories below manifest parent. Exact name union preserves missing counterparts; reject casefold/Unicode collision, symlink/nonregular JSON entries, oversized lists and output aliases. Atomic sorted manifest compatible with existing batch comparator. Actual MP4 comparison passed one pair and reported one missing pair; invalid scan preserves prior manifest.

## Verification

Integrated snapshot: 359 tests run; 358 passed, 1 optional OpenCV test skipped, zero failures (58.176 seconds). Three additional test methods and expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add optional per-case manifest labeling and immutable source digests at discovery time, validating source changes before comparison.

