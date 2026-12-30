# story checkpoint — 2026-12-31 KST

- Base: 04633a7d5c7a96380c4b0012ded48d6a63477ab0ed6017dabb0dd5190e85758d
- Changes: Support longer scene review and audio jobs; video_engine/story_scene_contract.py, tests/test_story_scene_contract.py.
- Test: `PYTHONPATH=tests:. python -m unittest -v test_story_scene_contract.SceneContractTests.test_long_render_jobs_preserve_scene_audio_review test_story_scene_contract.SceneContractTests.test_balanced_jobs_lower_peak_work_and_preserve_scene_timeline test_story_scene_contract.SceneContractTests.test_authored_action_windows_compile_for_quality_with_scene_local_offsets test_story_scene_contract.SceneContractTests.test_stable_ids_and_timing`
- Exit 0; 4 passed, 0 failed, 0 skipped; unittest .002s. Syntax: compileall passed.
- 3 -> 2 jobs for same 72 frames; exact scene-cut/audio sample windows preserved.
- Full suite/high resolution/GPU not run; PC/mobile uncommitted state unavailable; no paid backend.
- Next: Propagate explicit max_job_frames through action repair orchestration and verify across branches; no audio generation or final 1080p render.
