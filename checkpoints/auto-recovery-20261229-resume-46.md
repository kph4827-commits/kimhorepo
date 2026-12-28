# Auto development 46 — recovery

Base: e80d0588b397e03846bc2cf8f7749bcba4caeaf3b437e0ad73d65af899dfe6b7

Check stream-copy timestamps in one pass with constant extra working storage; fail fast on first cadence mismatch, preserve shifted origins and exact tolerance. Actual two-clip assembly passed.

Changes: video_engine/clip_assembly.py, tests/test_stream_cadence_early_exit.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_stream_cadence_early_exit test_fused_copy_probe test_single_clip_copy_policy; separately test_clip_assembly

```
test_early_rejection_and_shifted_origin (test_stream_cadence_early_exit.CadenceEarlyExit.test_early_rejection_and_shifted_origin) ... ok
test_one_probe_checks_format_and_timing (test_fused_copy_probe.FusedCopyProbe.test_one_probe_checks_format_and_timing) ... ok
test_reject_multiple_and_irregular_cadence (test_single_clip_copy_policy.SingleCopyPolicy.test_reject_multiple_and_irregular_cadence) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.003s

OK
test_assemble_two_verified_clips (test_clip_assembly.AssemblyTests.test_assemble_two_verified_clips) ... ok

----------------------------------------------------------------------
Ran 1 test in 1.356s

OK
```

Scope: targeted regressions only; full suite not run. Main unchanged. Next: Measure long-copy cadence performance.
