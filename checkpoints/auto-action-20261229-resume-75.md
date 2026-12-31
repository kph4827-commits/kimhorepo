# action development round 75
Base: bafd26a1e527037db4c87cbfa3fedd32ed2b4e58d84dbd76b9a90bbd72087128

Reverse canonical expanded or packed single-arm motion directly without IK/expand; independent rows, reject event metadata.
Changed: video_engine/arm_ik3d.py, tests/test_reverse_arm_motion.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_reverse_arm_motion test_packed_mirror test_mirror_arm

```
test_reject_metadata_and_bad_row (test_reverse_arm_motion.ReverseMotion.test_reject_metadata_and_bad_row) ... ok
test_reverse_equivalent_no_ik (test_reverse_arm_motion.ReverseMotion.test_reverse_equivalent_no_ik) ... ok
test_direct_matches_expanded (test_packed_mirror.PackedMirror.test_direct_matches_expanded) ... ok
test_invalid_row (test_packed_mirror.PackedMirror.test_invalid_row) ... ok
test_reflect_without_ik (test_mirror_arm.MirrorArm.test_reflect_without_ik) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.003s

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
