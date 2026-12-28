# Auto development 46 — story

Base: e27d901c01ebeac8b3c67967974bb7b3ee3f0dc88efd46d73d0d0d89014f5693

Reuse scalar JSON fields during packed v1 scene expansion rather than deep-copying every scalar; preserve mutable isolation and v1/v2 roundtrip. No wall-clock benchmark.

Changes: video_engine/story_scene_contract.py, tests/test_v1_scalar_plan_copy.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_v1_scalar_plan_copy test_packed_scene_plan test_indexed_scene_plan

```
test_roundtrip_and_mutable_isolation (test_v1_scalar_plan_copy.V1ScalarPlan.test_roundtrip_and_mutable_isolation) ... ok
test_roundtrip (test_packed_scene_plan.PackedPlanTests.test_roundtrip) ... ok
test_roundtrip_smaller (test_indexed_scene_plan.IndexedPlanTests.test_roundtrip_smaller) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.006s

OK
```

Scope: targeted regressions only; full suite not run. Main unchanged. Next: Benchmark large plan unpacking.
