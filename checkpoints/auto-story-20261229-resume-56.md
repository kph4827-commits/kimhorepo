# story development round 56 — 2026-12-29 KST

Base: c1d9789a5b7ab745350f26c777dbbaa6cc1131b1993c642cf2e19576bd4021a3

Streaming shot-local frame batches with bounded frame counts, no frame list.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_frame_batches test_frame_stride test_shot_spans

```
test_split_exact (test_frame_batches.FrameBatches.test_split_exact) ... ok
test_across_boundaries (test_frame_stride.FrameStride.test_across_boundaries) ... ok
test_clipped_spans (test_shot_spans.ShotSpans.test_clipped_spans) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.005s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_adaptive_render_and_cache (test_adaptive_pipeline.AdaptivePipeline.test_adaptive_render_and_cache) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.626s

OK
ADAPTIVE_PIPELINE frames=4 rendered=2 noise_threshold=.2 cache_hit=True bad_frame_fraction=0
```

Scope: targeted tests only. No full-suite, subjective visual quality or adaptive savings benchmark; main unchanged. Next: compatible efficiency improvements and targeted regression checks.
