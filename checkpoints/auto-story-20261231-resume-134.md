# story follow-up checkpoint — 2026-12-31 KST

- Base: 75b482ecd9e754ecf239d5f1f2738c3064db8cdec1fa1b0fb2d0b648d178d37a
- Changed: video_engine/story_scene_contract.py, tests/test_story_scene_contract.py.
- Test: `PYTHONPATH=tests:. python -m unittest -v test_story_scene_contract.SceneContractTests.test_long_repair_job_budget_and_exact_reuse test_story_scene_contract.SceneContractTests.test_long_render_jobs_preserve_scene_audio_review test_story_scene_contract.SceneContractTests.test_localized_static_repair_preserves_source_reason_and_reuses_jobs test_story_scene_contract.SceneContractTests.test_selective_repair_executes_only_failed_job_and_preserves_order` — 4 passed, 0 failed/skipped, 0.024s, exit 0; py_compile exit 0.
- Authored motion/retry plan defaults to 24; max_job_frames opt-in up to 96 shared with review/audio. Test 72 frames in 48+24 chunks; 47-frame budget prevents all rendering, 48 permits one affected job and reuses one unchanged job. Original file intact. Trusted callback mock; no claim of actual 48-frame rendering.
- Full unrelated suite / GPU / high-resolution not run. No paid backend; PC/mobile uncommitted status unavailable.
- Next: actual long rigged animation job delivery, localized repair with real encoder and controlled frame budget.
