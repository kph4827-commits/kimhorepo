# Run 39 — story

Base: 717f24f0ebed3d0fbbe6961fcd33cc3cf37da4149cfcfa9c6c798e314e180337

Implemented/lightweight: Indexed scene plan v2 hoists repeated scene identifiers into table; 30-job compact JSON v1 7939→7110 bytes; exact round trip, backward-compatible v1 decoding.

Expanded targeted regression at fifth incremental run: PYTHONPATH=tests:. python -m unittest -v test_indexed_scene_plan test_packed_scene_plan test_job_dialogue_windows test_dialogue_sweep test_job_direction test_scene_job_minimum; exit 0, 7 passed, 0 failed/skipped in selected tests, 0.027s. Unchanged unrelated tests not run. Overlay integration python -m unittest -v test_intentional_hold_pipeline: 1 passed in 9.160s; real 160x96 H264 7 frames at 24fps, 7→4 render operations, exact decoded pixels and 3/3 deliberate hold pairs. Temporary media removed, silent. No full merged regression, main/mobile changes or paid API. Next: production pipeline and higher-quality long scenes.
