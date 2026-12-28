# action development round 66 — 2026-12-29 KST

Base: 5556f5b970bf5e378a6bbbaaae0761a0363dcf83af8abdfb6fc0828b4ccb6b3d

Stationary transition fraction gate reuses computed motion distances.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_idle_fraction_gate test_idle_motion_gate test_peak_motion_frames

```
test_fraction (test_idle_fraction_gate.IdleFractionGate.test_fraction) ... ok
test_consecutive_idle_pairs (test_idle_motion_gate.IdleGate.test_consecutive_idle_pairs) ... ok
test_peak_indices (test_peak_motion_frames.PeakMotionFrames.test_peak_indices) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.002s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.033s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Scope: targeted tests, no full-suite, subjective visual quality or overall performance benchmark. Pixel comparison uses decoded self-reference, not perceptual validation. Motion byte budget limits serialized input not total process memory. Main unchanged.
