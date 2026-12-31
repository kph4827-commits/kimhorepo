# recovery checkpoint — 2026-12-27 — continuation 14

Previous verified branch head: 529d1bf518e70a83fe16f358f402d753b45b58a2fd9eb3c92b0770b24a29892c

## Implementation

emit transactional checkpoint rendering progress

Optional immutable progress events with prepared/reused/rendered/total counts, started, frame_prepared, ready_to_publish stages. Callback failure preserves prior output; publication also staged with progress-only callers. Actual 12-frame H264 cancel after 5 prepared, restart reused 5/rendered 7, 14 events through ready_to_publish. Counts represent prepared frames, not encoder completion; cooperative control not distributed locking.

## Verification

Integrated snapshot: 253 tests run; 252 passed, 1 optional OpenCV test skipped. Twelve new tests. Actual local smoke tests completed; temporary media removed. No paid API.

## Scope

Main and two mobile branches checked before edits. A new mobile AI commit changed PC desktop app and build workflow; no overlapping changes here.

## Next

Add bounded retry classification with explicit transient failure policy and progress-throttling option.

Separate working branch; no main/mobile merge; expected-parent nonforced ref update.

