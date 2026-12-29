# story development round 71
Base: 2206bc6b1a141b8dcc1032028dee5036b85f9649af5238499c71bd7dcdacb2ae

Indexed transition boundary iterator; empty intersection short-circuit, no per-frame expansion.
Changed: video_engine/storyboard.py, tests/test_transition_boundaries.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_transition_boundaries test_transition_filter test_camera_selection

```
test_half_open_and_clipping (test_transition_boundaries.TransitionBoundaries.test_half_open_and_clipping) ... ok
test_invalid_filter (test_transition_boundaries.TransitionBoundaries.test_invalid_filter) ... ok
test_combine_filters (test_transition_filter.TransitionFilter.test_combine_filters) ... ok
test_combined_selection_and_override (test_camera_selection.CameraSelection.test_combined_selection_and_override) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.003s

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
