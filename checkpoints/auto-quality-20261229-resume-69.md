# quality round 69 — 2026-12-29 KST

Base: d216c72c1a7ebc096f1330ed4d070cc4214f09faf637983dddd560dba7bce360

Share normalized temporal change with hold diagnostics instead of averaging same RGB difference twice; bound full inspection frames.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_hold_mean_reuse test_hold_diagnostics test_fused_inspection test_delivery_gate

```
test_shared_mean_and_limit (test_hold_mean_reuse.HoldMeanReuse.test_shared_mean_and_limit) ... ok
test_intentional_hold_and_violation (test_hold_diagnostics.HoldDiagnostics.test_intentional_hold_and_violation) ... ok
test_missing (test_hold_diagnostics.HoldDiagnostics.test_missing) ... ok
test_equivalent_and_one_decode (test_fused_inspection.FusedInspectionTests.test_equivalent_and_one_decode) ... ok
test_actual_delivery (test_delivery_gate.DeliveryTests.test_actual_delivery) ... ok

----------------------------------------------------------------------
Ran 5 tests in 1.837s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.893s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_storyboard boundary reads 526
video_engine.storyboard boundary reads 26
video_engine.base_blender_smoke PNG decodes cache2 9
video_engine.blender_smoke PNG decodes cache2 4
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. Verified cache snapshot reuse is opt-in; repeated requested bytes still count, and default re-verification preserved. PNG reuse trusts stat identity in the private render directory. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
