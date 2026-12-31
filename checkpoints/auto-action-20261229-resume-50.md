# Auto development 50 — action

Base: 55bafa6e2bba1b28e1dc4b3b4222a4bc1031e0ed9cc5b2dd4e0069d9cffff332

Bound intake to 17 contacts to reject overflow without exhausting iterators. Configurable sustained 2-16 RMS-block impulse detection using vectorized window checks. 2 blocks pass default, fail 3-block policy; 3 blocks pass stricter policy.

Changes: video_engine/duel_audio_sync.py, tests/test_impact_sustain_policy.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_impact_sustain_policy test_vector_impact_rms test_duel_audio_tail

```
test_bounded_contacts (test_impact_sustain_policy.SustainPolicy.test_bounded_contacts) ... ok
test_configurable_persistence (test_impact_sustain_policy.SustainPolicy.test_configurable_persistence) ... ok
test_one_reduction_for_all_blocks (test_vector_impact_rms.VectorImpactRMS.test_one_reduction_for_all_blocks) ... ok
test_decoded_close_original_impulses (test_duel_audio_tail.TailTests.test_decoded_close_original_impulses) ... ok
test_invalid_tail (test_duel_audio_tail.TailTests.test_invalid_tail) ... ok

----------------------------------------------------------------------
Ran 5 tests in 1.596s

OK
AUDIO_CLOSE_IMPACTS [(0.0, 7500.398134053429), (0.0, 1149.6366072614956)]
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

Scope: targeted tests + representative integration, not full suite; no runtime speed benchmark. Main unchanged. Next: Measure longer impact sequences and threshold calibration.
