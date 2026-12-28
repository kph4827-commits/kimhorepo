# Auto development 46 — quality

Base: 46bcdb9100497d15bb4d0100633862d3bac5464da100f5ae2338d6e0ed8fd451

Avoid copying already RGB frames before region motion analysis; conversion calls 2 -> 0 for two RGB frames, preserved RGBA conversion and exact result.

Changes: video_engine/decoded_quality.py, tests/test_region_rgb_reuse.py.

Tests: PYTHONPATH=.:tests python -m unittest -v test_region_rgb_reuse test_multi_region_motion test_region_motion

```
test_rgb_skips_conversion_rgba_preserves_results (test_region_rgb_reuse.RGBRegionReuse.test_rgb_skips_conversion_rgba_preserves_results) ... ok
test_equivalence (test_multi_region_motion.MultiRegionTests.test_equivalence) ... ok
test_invalid (test_multi_region_motion.MultiRegionTests.test_invalid) ... ok
test_invalid_region (test_region_motion.RegionTests.test_invalid_region) ... ok
test_localized_change (test_region_motion.RegionTests.test_localized_change) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.013s

OK
```

Scope: targeted regressions only; full suite not run. Main unchanged. Next: Check region metrics on longer clips.
