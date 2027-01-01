# quality development round 71
Base: 6231f53d869fcbabe04b85c7a268e2d6ebaa4a5161869d488c2288784f90b5ed

Opt-in exact RGB prefilter: 4 -> 1 RGB difference calls, identical report.
Changed: video_engine/decoded_quality.py, tests/test_exact_prefilter.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_exact_prefilter test_exact_frame_gate test_pixel_mask_reuse

```
test_invalid_policy (test_exact_prefilter.ExactPrefilter.test_invalid_policy) ... ok
test_output_and_calls (test_exact_prefilter.ExactPrefilter.test_output_and_calls) ... ok
test_skip_exact_work (test_exact_frame_gate.ExactFrameGate.test_skip_exact_work) ... ok
test_reuse_and_worst (test_pixel_mask_reuse.PixelMaskReuse.test_reuse_and_worst) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.005s

OK
```

Cross-branch actual Blender/FFmpeg integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests /usr/bin/python3 -m unittest -v test_bounded_preview_pipeline
```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 6.153s

OK
BOUNDED_PREVIEW frames=4 rendered=4 input_bytes=823 hits=1
```

Initial pytest unavailable; used unittest. Quality mock corrected to closable generator, reran successfully. Full regression, main merge, commercial quality, whole-system timings untested. Exact prefilter is opt-in and may add work on mostly nonidentical content. Verified snapshot is opt-in, requires immutable artifacts for duration of iterator. Reverse orbit actual integration used four 64x64 frames, no separate duplicate render. Next: carry orbit policy into scene job contract and verify cache identity, measure larger preview. No paid API.
