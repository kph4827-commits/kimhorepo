# quality checkpoint — 2026-12-27 — continuation 20

Previous verified branch head: fad9b738da516c847b93ba0202eab243f397196b3f35800541cf777935d42170

## Implementation

compare verified QA reports using reference and policy identity

Hash ordered reference timestamps, dimensions and RGB pixels, record full effective comparison policy. Compare same-identity reports and classify shot severity changes. Actual two 3-frame H264 videos, injected error detected as new high-failure shot A and global regression. Changed threshold or reference rejected; legacy reports lacking identity rejected.

## Verification

Integrated snapshot: 321 tests run; 320 passed, 1 optional OpenCV test skipped. Ten new tests. Actual local encoding smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add per-shot metric-delta gates for compatible reports and readable machine-exported regression summary.

