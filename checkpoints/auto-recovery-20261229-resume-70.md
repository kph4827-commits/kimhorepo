# recovery round 70 — 2026-12-29 KST

Base: 89fa0ba59e8fdc4433afd791ca879cfb466701adc15143daa0d808c62229b2b0

Dry-run scene render job grouping without disk access; reuse identity hash for repeated source span/camera and cap unique work.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_scene_job_dedup_plan test_cache_key_details test_verified_snapshot test_batch_preflight

```
test_group_same_render_input (test_scene_job_dedup_plan.DedupPlan.test_group_same_render_input) ... ok
test_repeat_key_and_preflight (test_cache_key_details.CacheKeyDetails.test_repeat_key_and_preflight) ... ok
test_repeat_and_budget (test_verified_snapshot.VerifiedSnapshot.test_repeat_and_budget) ... ok
test_invalid_late_job_no_render (test_batch_preflight.BatchPreflightTests.test_invalid_late_job_no_render) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.010s

OK
VERIFICATION_CALLS default=3 snapshot=1
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.386s

OK
BOUNDED_PREVIEW frames=4 rendered=4 input_bytes=823 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code or mirrored IK equivalent:
```
video_engine.base_decoded_quality square calls 4 mask calls 4 mae 63.75
video_engine.decoded_quality square calls 1 mask calls 1 mae 63.75
explicit mirrored IK solves 5
reused mirror IK solves 0 equivalent True
```

Remaining: full regression, main integration, high-resolution quality, whole-system performance benchmark. Orbit is a fixed arc and cannot reuse static geometry frames because camera changes. RGB byte budget applies only to the LRU, not peak image/process memory. Mirroring does not model new asymmetric motion. Dry-run groups are intended work, not cache hits. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
