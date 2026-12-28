# quality checkpoint — 2026-12-28 — continuation 27

Previous verified branch head: 66b7a089fe87ad96e2dff1f055d2f379a74084c4b9e64d91e155356449e0d19d

## Implementation

pin discovered quality report bytes and preserve case labels

Opt-in immutable SHA256 pins for exact source bytes, null pin for expected absence; detect both replaced and newly appeared reports, mark changed case invalid without comparing stale identities. Read bounded regular files with no-follow and stable file-stat checks; preserve optional case labels. Actual matched and missing MP4 QA and post-discovery mutation/new-file tests; legacy manifests remain supported.

## Verification

Integrated snapshot: 362 tests run; 361 passed, 1 optional OpenCV test skipped, zero failures (58.925 seconds). Three additional test methods and expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add a safe pinned-manifest refresh/diff operation that lists changed cases and writes a distinct manifest only upon explicit refresh.

