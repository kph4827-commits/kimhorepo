# render checkpoint — 2026-12-27 — continuation 18

Previous verified branch head: 915026091c11bb8ef5c06629ca499111ca30dc93cdf5605aecd4ef589c874de3

## Implementation

gate noisy benchmark timing using reported MAD

Optional max relative MAD gate reports timing inconclusive when missing or noisy, never suppresses independent size and MSE regressions. Legacy/historical reports without MAD remain usable without the new policy; no pooled dispersion fabricated. Actual six encodes: baseline/current relative MAD 0.04242/0.02783, duration +0.005802s, size/MSE unchanged, passed under .5 MAD limit and .1s timing noise floor; injected noisy measurement inconclusive.

## Verification

Integrated snapshot: 302 tests run; 301 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

All five branch heads, open issues, PRs and main/mobile heads checked before development and publication. Main/mobile branches unchanged; local separate branch updates only.

## Next

Add optional repeat-until-stable suite policy with bounded runtime and explicit inconclusive exit.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

