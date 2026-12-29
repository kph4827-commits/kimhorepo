# recovery development round 71
Base: de7f4531a32bff9c416ff50edd12a8714807ac60b938c51fa7d2d42d6987e39e

Opt-in immutable per-batch verified artifact snapshot: 3 -> 1 materialization calls, independent result manifests and byte budgets retained.
Changed: video_engine/render_job_cache.py, tests/test_verified_job_reuse.py, integration_tests/test_bounded_preview_pipeline.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_verified_job_reuse test_scene_job_dedup_plan test_verified_snapshot

```
test_default_rechecks (test_verified_job_reuse.VerifiedJobReuse.test_default_rechecks) ... ok
test_reuse_and_budget (test_verified_job_reuse.VerifiedJobReuse.test_reuse_and_budget) ... ok
test_group_same_render_input (test_scene_job_dedup_plan.DedupPlan.test_group_same_render_input) ... ok
test_repeat_and_budget (test_verified_snapshot.VerifiedSnapshot.test_repeat_and_budget) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.020s

OK
VERIFICATION_CALLS default=3 snapshot=1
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
