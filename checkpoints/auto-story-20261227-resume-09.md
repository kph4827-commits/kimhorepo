# story checkpoint — 2026-12-27 — continuation 9

Previous verified branch head: 9d9def20e83a09c1181d64f725cc96ae1dd7bd535383f676666123bb1cf339c1

## Implementation

author specified dialogue cue timing

Optional exact local start/end per dialogue line; preserve intentional gaps, validate shot boundaries/order/mixed mode and millisecond rounding; existing estimated mode retained. Real 320x180 12 fps two-shot video: 24 frames, 4176 B; Korean cues 0.700–1.150s and 1.350–1.900s. Author-provided timings, not measured speech recognition.

## Verification

Restored exact source from repository (168 files plus verify script; no overlapping branch changes). Integrated snapshot: 195 tests, 194 passed, 1 optional OpenCV skipped, 0 failures (5.811 s). Temporary test media removed. No paid API.

## Next

Validate measured voice track against cues, integrate voice/audio authoring.

Separate work branch; no main/mobile merge; non-forced ref update with expected parent.

