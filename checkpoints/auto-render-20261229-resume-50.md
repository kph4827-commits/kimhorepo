# Auto development 50 — render

Base: 3b41314c5436999dfd76664e6ca3c2eb2aae881c536daff56caf5bed2b454642

High-angle camera adds overhead composition; already-RGB PNG decode uses loaded image without copy (2 -> 0 convert calls for sample), preserves image difference validation. Real Blender render passed.

Changes: video_engine/blender_smoke.py, tests/test_high_angle_rgb_png.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_high_angle_rgb_png test_duel_tracking_render test_png_pair_cache; extra test_png_repeat_cache test_png_validation_reuse test_repeat_render_policy

```
test_actual_high_angle (test_high_angle_rgb_png.HighAngleRGB.test_actual_high_angle) ... ok
test_rgb_png_no_copy (test_high_angle_rgb_png.HighAngleRGB.test_rgb_png_no_copy) ... ok
test_bimanual_tracking_reuses_static_frames (test_duel_tracking_render.DuelTrackingRender.test_bimanual_tracking_reuses_static_frames) ... ok
test_secondary_required (test_duel_tracking_render.DuelTrackingRender.test_secondary_required) ... ok
test_symmetric_pair_once (test_png_pair_cache.PNGPairCache.test_symmetric_pair_once) ... ok

----------------------------------------------------------------------
Ran 5 tests in 6.291s

OK
test_nonconsecutive_inode_cache_is_bounded (test_png_repeat_cache.RepeatPNGCache.test_nonconsecutive_inode_cache_is_bounded) ... ok
test_links_and_copies (test_png_validation_reuse.PNGValidationReuse.test_links_and_copies) ... ok
test_requires_explicit_static_reuse (test_repeat_render_policy.RepeatRenderPolicy.test_requires_explicit_static_reuse) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.162s

OK
```

Cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_high_angle_cache_only_pipeline

```
test_linear_high_angle_cache_hit_and_timed_quality (test_high_angle_cache_only_pipeline.HighAngleCacheOnlyPipeline.test_linear_high_angle_cache_hit_and_timed_quality) ... ok

----------------------------------------------------------------------
Ran 1 test in 4.765s

OK
HIGH_ANGLE_CACHED True MEAN_MAE 0.0
500 shots, 10000 ordered queries, 5 trials, median seconds: 0.04234167399999933 0.007755204999966736
```

Scope: targeted and selected expanded regression tests plus actual integration; not full suite. Benchmark only timeline lookup. Main unchanged. Next: Improve framing checks on larger moving shots.
