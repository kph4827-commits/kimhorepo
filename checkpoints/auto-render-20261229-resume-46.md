# Auto development 46 — render

Base: 1391da38f11b65421ed14bb6d5d29921b466341252fcb1ebfe1fc4e2119296b7

Compare only joint geometry during opt-in adjacent static reuse, ignoring non-rendered pose metadata. Actual Blender 2-frame test: render count 2 -> 1, 1 reused.

Changes: video_engine/blender_smoke.py, tests/test_render_pose_metadata_reuse.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_render_pose_metadata_reuse test_repeat_render_policy test_motion_input_compact

```
test_metadata_changes_do_not_render_identical_geometry (test_render_pose_metadata_reuse.RenderMetadataReuse.test_metadata_changes_do_not_render_identical_geometry) ... ok
test_requires_explicit_static_reuse (test_repeat_render_policy.RepeatRenderPolicy.test_requires_explicit_static_reuse) ... ok
test_only_consumed_fields (test_motion_input_compact.CompactMotionInput.test_only_consumed_fields) ... ok

----------------------------------------------------------------------
Ran 3 tests in 4.080s

OK
```

Scope: targeted regressions only; full suite not run. Main unchanged. Next: Measure representative multi-arm render parity.
