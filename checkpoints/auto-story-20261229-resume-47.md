# Auto development 47 — story

Base: c86757e2a2467e03e327a3e168539a281cbef9b36f176b31922fcb6bdcdfa96d

Optional max_dialogue_windows prevents oversized output; ordered sweep avoids allocating per-job cue slices. Exact four-window limit accepted, three-window limit rejected; v1 packing unchanged.

Changes: video_engine/story_scene_contract.py, tests/test_dialogue_window_budget.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_dialogue_window_budget test_dialogue_sweep test_scene_job_budget test_v1_scalar_plan_copy

```
test_exact_limit_and_split (test_dialogue_window_budget.DialogueWindowBudget.test_exact_limit_and_split) ... ok
test_many_chunks_and_exact_coverage (test_dialogue_sweep.SweepTests.test_many_chunks_and_exact_coverage) ... ok
test_budget_rejects_before_allocating_jobs (test_scene_job_budget.SceneJobBudget.test_budget_rejects_before_allocating_jobs) ... ok
test_roundtrip_and_mutable_isolation (test_v1_scalar_plan_copy.V1ScalarPlan.test_roundtrip_and_mutable_isolation) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.016s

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

Scope: targeted tests + representative integration, not full suite; no runtime speed benchmark. Main unchanged. Next: Measure large scene/dialogue plans.
