# render round 66 — 2026-12-29 KST

Base: b8cf6df35b64803a3024e92a58332ab703a5d22c728ec1ca8064f826899abb7f

Publish verified private MP4 by same-filesystem hard link; preserve no-overwrite and use staged copy on cross-device fallback.

Focused tests (final exit 0): PYTHONPATH=.:tests python -m unittest -v test_output_publication test_output_byte_budget

```
test_cross_device_fallback (test_output_publication.OutputPublication.test_cross_device_fallback) ... ok
test_link_and_no_overwrite (test_output_publication.OutputPublication.test_link_and_no_overwrite) ... ok
test_invalid (test_output_byte_budget.OutputByteBudget.test_invalid) ... ok
test_reject_before_publish (test_output_byte_budget.OutputByteBudget.test_reject_before_publish) ... ok

----------------------------------------------------------------------
Ran 4 tests in 3.548s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.987s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured call counts, identical input and original GitHub code:
```
video_engine.base_decoded_quality region mean calls 8
video_engine.decoded_quality region mean calls 4
video_engine.base_storyboard job dicts 12 jobs reported 12
video_engine.storyboard job dicts 0 jobs reported 12
video_engine.base_arm_ik3d unsynchronized conversion joint checks 18
video_engine.arm_ik3d unsynchronized conversion joint checks 0
```

Remaining: full regression, main integration, high-resolution quality and end-to-end performance benchmark. Hardlink avoids copy only on supported same-filesystem paths; fallback copy preserved. Activity limits optional, not perceptual scoring. 64x64 CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
