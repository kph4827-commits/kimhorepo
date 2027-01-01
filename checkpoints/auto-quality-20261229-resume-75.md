# quality development round 75
Base: 19f8317bfdf98949484b14f03cf1f0ebf6f36f98b6baf55dc416fc6728326a68

Optional local seam context ratios; shared adjacent pairs evaluated once, absolute gate unchanged; context prefix reads required extra frames.
Changed: video_engine/decoded_quality.py, tests/test_seam_context.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_seam_context test_seam_summary test_seam_prefix

```
test_shared_context (test_seam_context.SeamContext.test_shared_context) ... ok
test_tail_context_and_policy (test_seam_context.SeamContext.test_tail_context_and_policy) ... ok
test_invalid_setting (test_seam_summary.SeamSummary.test_invalid_setting) ... ok
test_summary_and_exact_skip (test_seam_summary.SeamSummary.test_summary_and_exact_skip) ... ok
test_early_stop_and_close (test_seam_prefix.SeamPrefix.test_early_stop_and_close) ... ok
test_invalid_empty (test_seam_prefix.SeamPrefix.test_invalid_empty) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.005s

OK
```

Cross-branch actual Blender/FFmpeg integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests /usr/bin/python3 -m unittest -v test_orbit_step_quality
```
test_bounded_smooth_orbit (test_orbit_step_quality.OrbitStepQuality.test_bounded_smooth_orbit) ... ok

----------------------------------------------------------------------
Ran 1 test in 8.258s

OK
ORBIT_STEP_QUALITY frames=8 seam=0.068019 default_pass=True step_bound=19.285714 context_ratio=1.2883 second_render_count=0
```

Actual two 4-frame 64x64 clips under 20-deg guard; second cache-only request with 25-deg guard has 2 hits and zero new renders. Default seam .08 passes, same .068019 as prior same input. Context ratio descriptive only, not pass gate. Cache guard treated as nonvisual even for custom render callbacks; callbacks must honor semantics. Older guard-keyed entries may be missed once; no migration. Repeated cycle output still requires independent list copies. Full regression/main merge/high-resolution/commercial quality/whole-system timing not run. Next: configurable preview resource profiles and packed pose slicing while preserving validation. No paid API.
