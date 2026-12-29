# render round 68 — 2026-12-29 KST

Base: a1b520c1fc8b497777a7e12c92d83de54f93a2508fd3aa798c6f4bdc53978eb2

Bounded configurable decoded PNG LRU (1..8 frames, default 2), plus original moonlight illumination preset.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_png_cache_profile test_png_repeat_cache test_png_pair_cache

```
test_cache_tradeoff (test_png_cache_profile.PNGCacheProfile.test_cache_tradeoff) ... ok
test_moonlight (test_png_cache_profile.PNGCacheProfile.test_moonlight) ... ok
test_nonconsecutive_inode_cache_is_bounded (test_png_repeat_cache.RepeatPNGCache.test_nonconsecutive_inode_cache_is_bounded) ... ok
test_symmetric_pair_once (test_png_pair_cache.PNGPairCache.test_symmetric_pair_once) ... ok

----------------------------------------------------------------------
Ran 4 tests in 3.392s

OK
PNG_DECODES cache2=9 cache3=3
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.455s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_arm_ik3d vector validations 8
video_engine.arm_ik3d vector validations 5
video_engine.base_decoded_quality ROI boundary calculations 12
video_engine.decoded_quality ROI boundary calculations 4
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. PNG LRU tradeoff: 3 cached frames instead of 2 reduces repeated decoding on 3-way alternating sample, increases memory cap; defaults unchanged. Camera filter refers to authored camera, override changes output only. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
