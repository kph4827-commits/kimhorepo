# story development round 63 — 2026-12-29 KST

Base: d5dd7a6df3c644473f3643e069c33754b4fce0102e0ce0ea886b18374970655f

Optional total frame budget preflight for selected shot batches and render jobs.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_selected_frame_budget test_camera_override test_render_job_summary

```
test_selected_budget (test_selected_frame_budget.SelectedFrameBudget.test_selected_budget) ... ok
test_preview_camera (test_camera_override.CameraOverride.test_preview_camera) ... ok
test_summary_and_filter (test_render_job_summary.RenderJobSummary.test_summary_and_filter) ... ok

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
