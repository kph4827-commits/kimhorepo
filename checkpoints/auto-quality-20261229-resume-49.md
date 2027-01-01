# Auto development 49 — quality

Base: b69892c4e67bef4c734504a9d898477aba8bb927ad82ff021560f7773386014f

Convert only frames immediately adjacent to seam boundaries, while decoding all frames to preserve count and errors. 10 frames/2 seams: 10 -> 4 RGB conversions; optional decode frame budget.

Changes: video_engine/decoded_quality.py, tests/test_sparse_seam_conversion.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_sparse_seam_conversion test_clip_seams test_region_rgb_reuse

```
test_only_adjacent_frames_converted (test_sparse_seam_conversion.SparseSeams.test_only_adjacent_frames_converted) ... ok
test_sudden_cut (test_clip_seams.SeamTests.test_sudden_cut) ... ok
test_rgb_skips_conversion_rgba_preserves_results (test_region_rgb_reuse.RGBRegionReuse.test_rgb_skips_conversion_rgba_preserves_results) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.826s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_duel_tracking_pipeline

```
test_bimanual_story_render_and_seam (test_duel_tracking_pipeline.DuelTrackingPipeline.test_bimanual_story_render_and_seam) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.566s

OK
DUEL_TRACKING {'frames': 2, 'passed': True, 'seams': [{'frame': 1, 'change': 0.0654778773488562, 'passed': True}]}
500 shots, 10000 identical queries, 3 trials, median seconds: 0.15840616299988142 0.012389046999942366
```

Scope: targeted regressions and one actual integration; not whole suite. Benchmark is lookup only, not rendering speed. Main unchanged. Next: Benchmark long-video sparse seam analysis.
