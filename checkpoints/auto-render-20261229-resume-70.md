# render round 70 — 2026-12-29 KST

Base: ad8df5654190b0e87ea738e2b809342d62b5d5c5f72b0d26a89c51b7415de0a2

Original orbit camera arc; reject static-frame reuse for moving camera; clamp decoded RGB LRU capacity to optional pixel-byte budget.

Focused tests (exit 0): PYTHONPATH=.:tests python -m unittest -v test_orbit_budget test_lazy_png_pair_decode test_render_threads

```
test_early_guards (test_orbit_budget.OrbitBudget.test_early_guards) ... ok
test_orbit (test_orbit_budget.OrbitBudget.test_orbit) ... ok
test_evicted_pairs_and_new_pair (test_lazy_png_pair_decode.LazyPNGPair.test_evicted_pairs_and_new_pair) ... ok
test_side_profile (test_lazy_png_pair_decode.LazyPNGPair.test_side_profile) ... ok
test_preflight (test_render_threads.RenderThreads.test_preflight) ... ok
test_single_thread_render (test_render_threads.RenderThreads.test_single_thread_render) ... ok

----------------------------------------------------------------------
Ran 6 tests in 11.221s

OK
```

Cross-branch local integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests python -m unittest -v test_bounded_preview_pipeline

```
test_bounded_preview (test_bounded_preview_pipeline.BoundedPreviewPipeline.test_bounded_preview) ... ok

----------------------------------------------------------------------
Ran 1 test in 5.386s

OK
BOUNDED_PREVIEW frames=4 rendered=4 input_bytes=823 hits=1
```

Baseline/current measured counts on identical test inputs and original GitHub code or mirrored IK equivalent:
```
video_engine.base_decoded_quality square calls 4 mask calls 4 mae 63.75
video_engine.decoded_quality square calls 1 mask calls 1 mae 63.75
explicit mirrored IK solves 5
reused mirror IK solves 0 equivalent True
```

Remaining: full regression, main integration, high-resolution quality, whole-system performance benchmark. Orbit is a fixed arc and cannot reuse static geometry frames because camera changes. RGB byte budget applies only to the LRU, not peak image/process memory. Mirroring does not model new asymmetric motion. Dry-run groups are intended work, not cache hits. CPU preview and decoded self-reference do not establish commercial quality. Main unchanged.
