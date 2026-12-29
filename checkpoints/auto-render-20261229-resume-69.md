# render round 69 — 2026-12-29 KST

Base: 7b223f97672472272482c58435c0883af2c0447b4c23d3c5a03f3ac0d4a0d77d

Skip decoding previously validated PNGs when their adjacent-pair difference is already known; lazily load missing input on unknown pair; add side-profile camera.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_lazy_png_pair_decode test_png_cache_profile test_png_repeat_cache test_png_validation_reuse test_png_pair_cache

```
test_evicted_pairs_and_new_pair (test_lazy_png_pair_decode.LazyPNGPair.test_evicted_pairs_and_new_pair) ... ok
test_side_profile (test_lazy_png_pair_decode.LazyPNGPair.test_side_profile) ... ok
test_cache_tradeoff (test_png_cache_profile.PNGCacheProfile.test_cache_tradeoff) ... ok
test_moonlight (test_png_cache_profile.PNGCacheProfile.test_moonlight) ... ok
test_nonconsecutive_inode_cache_is_bounded (test_png_repeat_cache.RepeatPNGCache.test_nonconsecutive_inode_cache_is_bounded) ... ok
test_links_and_copies (test_png_validation_reuse.PNGValidationReuse.test_links_and_copies) ... ok
test_symmetric_pair_once (test_png_pair_cache.PNGPairCache.test_symmetric_pair_once) ... ok

----------------------------------------------------------------------
Ran 7 tests in 6.718s

OK
PNG_DECODES cache2=4 cache3=3
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.893s

OK
BOUNDED_PREVIEW frames=4 rendered=2 input_bytes=248 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code:
```
video_engine.base_storyboard boundary reads 526
video_engine.storyboard boundary reads 26
video_engine.base_blender_smoke PNG decodes cache2 9
video_engine.blender_smoke PNG decodes cache2 4
```

Remaining: full regression, main integration, high-resolution quality and whole-system performance benchmark. Verified cache snapshot reuse is opt-in; repeated requested bytes still count, and default re-verification preserved. PNG reuse trusts stat identity in the private render directory. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
