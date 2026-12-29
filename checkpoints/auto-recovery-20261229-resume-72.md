# recovery development round 72
Base: 7e325cc5a7a0600b8057e4a0c4bad8d91181627f05b9456dccd63e29594dbb75

Use orbit phase/sweep in render cache identity and forward settings; legacy defaults preserved; same motion different phase not deduplicated.
Changed: video_engine/render_job_cache.py, tests/test_orbit_cache_window.py, integration_tests/test_bounded_preview_pipeline.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_orbit_cache_window test_scene_job_dedup_plan test_verified_job_reuse

```
test_identity_and_forwarding (test_orbit_cache_window.OrbitCacheWindow.test_identity_and_forwarding) ... ok
test_invalid_phase (test_orbit_cache_window.OrbitCacheWindow.test_invalid_phase) ... ok
test_group_same_render_input (test_scene_job_dedup_plan.DedupPlan.test_group_same_render_input) ... ok
test_default_rechecks (test_verified_job_reuse.VerifiedJobReuse.test_default_rechecks) ... ok
test_reuse_and_budget (test_verified_job_reuse.VerifiedJobReuse.test_reuse_and_budget) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.007s

OK
```

Cross-branch actual Blender/FFmpeg integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests /usr/bin/python3 -m unittest -v test_bounded_preview_pipeline
```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 6.843s

OK
BOUNDED_PREVIEW frames=4 rendered=4 input_bytes=823 hits=1
```

Actual 4-frame subset of 8-frame orbit with offset 2, verified reported start angle -70-90*2/7 and cache hit. Other split windows checked via unit tests only, not a full stitched movie. Prefilter opt-in; mostly different frames can add work. Continuous orbit opt-in on FrameTimeline job generator, not yet legacy packed scene-plan serialization; tiny per-frame motion can trip existing motion change guard. Reverse canonical single-arm only, no contact events. Full regression/main integration/high resolution/perceptual quality/whole-system timing not run. Next: packed scene contract phase preservation and short seam validation across two clips. No paid API.
