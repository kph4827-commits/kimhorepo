# Estimate story pixel-sample workload

Base: 42a13068b2686db02a51966e68cb5daf1ecc5c4c24fde517be17758add8ac1e9

Changed video_engine/story_scene_contract.py, tests/test_scene_sample_budget.py.

Targeted unit tests: 2 passed.

```
test_workload (test_scene_sample_budget.SceneSampleBudget.test_workload) ... ok
test_summary_no_jobs (test_scene_render_budget.SceneRenderBudget.test_summary_no_jobs) ... ok

----------------------------------------------------------------------
Ran 2 tests in 0.001s

OK
```

Five-branch local integration: actual Blender/FFmpeg 8-frame 64x64 preview, two clips, seam 0.068019 (limit 0.08), context ratio 1.2883 (limit 2), compatible cache policy reused both clips, zero repeat rendering. Pixel-sample and decoded RGB budgets are estimates/payload accounting, not actual peak process RAM or GPU execution time. Full regression and production resolution not tested. Main branch unchanged.
