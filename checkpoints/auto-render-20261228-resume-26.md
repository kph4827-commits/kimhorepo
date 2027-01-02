# render checkpoint — 2026-12-28 — continuation 26

Previous verified branch head: 8c78c7b40ddd39cc10fd79d55aea1330e92f5022aea18633db9c5acdc6ff0efd

## Implementation

export bounded offline benchmark rankings with input provenance

CLI reads one local report <=16 MiB; validates 1–12 distinct scenes, 2–16 profiles per scene, profile fields and recorded environment, then ranks matched workloads with MAD uncertainty. Atomically exports exact input SHA256, mode, environment, threshold and frontier; exit 0 measured, 3 inconclusive, 2 invalid. Actual two-scene/two-profile three-repeat encoding fixture; input changes and missing MAD exercised, prior report preserved on invalid input. Actual tiny fixture: CRF18 0.144 s / 3033 B, CRF28 0.160 s / 3161 B; both undominated.

## Verification

Integrated snapshot: 359 tests run; 358 passed, 1 optional OpenCV test skipped, zero failures (58.176 seconds). Three additional test methods and expanded existing tests. Actual local encoding tests completed; temporary media removed; no paid API.

## Scope

All five run-now requests accepted. Checked all five branches, open issues, PRs, main and three mobile branches. Separate working branches; no main/mobile merge; expected-parent nonforced ref update.

## Next

Add a bounded candidate filter for user-specified output byte and quality budgets; leave unmatched/noisy profiles explicitly unverified.

