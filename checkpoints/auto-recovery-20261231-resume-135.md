# recovery checkpoint 135 — 2026-12-31 KST

Base: 4831607f90d29e39e657dbd29749745f33d2433525bc5c54bfa1145bef0d9dbc
Branch: auto/recovery-20261227-1628

## Implemented / optimization
Optional min_view_opacity_milli (1..1000) across generation, cache-only, binding and scene materialization. Alpha-weighted coverage rejects nearly invisible images, not merely nonzero pixels. Share single image decode / bounded stripes with distinct-pixel checks (2 image checks for 2 views, no extra decode). CPU original 128x160 front/side/back generated and cache-reused; two characters scene binding verified. No trained AI or perceptual quality claim.

## Changed files
- video_engine/character_asset_cache.py
- tests/test_scene_character_bindings.py

## Actual validation
`PYTHONPATH=tests:. python -m unittest -v test_scene_character_bindings.SceneCharacterBindingTests.test_opacity_coverage_rejects_near_invisible_views_and_preserves_cache test_scene_character_bindings.SceneCharacterBindingTests.test_distinct_visible_pixels_ignore_hidden_rgb_and_reject_empty_view test_scene_character_bindings.SceneCharacterBindingTests.test_uniform_character_views_policy_and_cache_reuse test_scene_character_bindings.SceneCharacterBindingTests.test_distinct_view_fingerprints_reject_duplicate_images_without_extra_decode test_character_asset_cache`

15/15 passed, 0 failed, 0 skipped, 0.180s (final rerun after scene propagation checks); exit 0. `python -m compileall -q dec31next` exit 0. Focused tests only; unrelated suites and full 1080p/4K, GPU training, real device sync not executed. No paid API. No full production-quality claim. Wall-clock performance before/after not measured; actual workload counts above. Main not modified.

## Next
Integrate verified rigged original model adapter and perceptual identity checks; actual learned generation pending.
