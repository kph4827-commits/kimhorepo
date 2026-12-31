# Auto development 47 — recovery

Base: 5223a4475b7f52731e0f5c2c0af5e37ac7b212bd01456b4bd3fb8037883120a8

Reject incompatible byte count, digest format or non-regular file before hashing. Invalid manifests 0 hashes; matched sizes still full race-aware hash; same-size changed bytes rejected.

Changes: video_engine/stage_artifact.py, tests/test_artifact_fast_rejection.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_artifact_fast_rejection test_stage_artifact test_cache_hash_budget

```
test_hash_only_when_size_and_digest_valid (test_artifact_fast_rejection.ArtifactFastRejection.test_hash_only_when_size_and_digest_valid) ... ok
test_limits (test_stage_artifact.StageArtifactTests.test_limits) ... ok
test_resume_validation (test_stage_artifact.StageArtifactTests.test_resume_validation) ... ok
test_batch_reuses_identical_job (test_cache_hash_budget.CacheBudgetTests.test_batch_reuses_identical_job) ... ok
test_one_hash_per_miss_or_hit (test_cache_hash_budget.CacheBudgetTests.test_one_hash_per_miss_or_hit) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.013s

OK
```

Representative cross-branch integration: PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_repeat_pose_pipeline

```
test_repeat_pose_output_parity (test_repeat_pose_pipeline.RepeatPosePipeline.test_repeat_pose_output_parity) ... ok

----------------------------------------------------------------------
Ran 1 test in 11.124s

OK
MOTION_INPUT_BYTES 553 465
PNG_DECODES [4, 2] LUMA_PARITY True
COPY_PROBES 2
PAIR_DIFFS [3, 1] STREAM_COPY True COPY_EXACT True
RENDER_COUNTS [4, 2] EXACT True SSIM 1.0 ASSEMBLED 8 INPUT_HASHES 2 PROBES_INCL_OUTPUT 2
```

Scope: targeted tests + representative integration, not full suite; no runtime speed benchmark. Main unchanged. Next: Measure cache miss I/O on large artifacts.
