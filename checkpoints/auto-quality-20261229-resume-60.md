# quality development round 60 — 2026-12-29 KST

Base: 707e95cdfc3371d23cda9451504b5ecbafe1dfb85f25f9c199ff37a35d559d09

Optional pixel-region comparison with region-sized error buffer and correct metric denominators.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_compare_pixel_region test_frame_psnr_gate test_compare_frame_gate

```
test_region_only (test_compare_pixel_region.PixelRegion.test_region_only) ... ok
test_worst_frame_gate (test_frame_psnr_gate.FramePSNRGate.test_worst_frame_gate) ... ok
test_single_buffer_and_worst_gate (test_compare_frame_gate.FrameGate.test_single_buffer_and_worst_gate) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.007s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_selected_render (test_selected_pipeline.SelectedPipeline.test_selected_render) ... ok

----------------------------------------------------------------------
Ran 1 test in 3.773s

OK
SELECTED_PIPELINE frames=4 rendered=2 region=32x32 cached=1
```

Scope: targeted tests only; no full-suite or perceptual quality benchmark. Region comparison reduces comparison pixels, not decoder size. Cache miss budget is per invocation; previously completed clips remain available. Selected shot names match all occurrences. Main unchanged.
