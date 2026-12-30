# render resume 126 — 2026-12-30 KST

Parent: fb7cda790aed17324730365f9008a6c9fa7acc9b3a29cb404e2ff34d84c4140f

## Implementation and actual verification
Replace retained rounded pose/morph tuples with streamed SHA-256 signatures; canonicalize signed zero. Distinct counts unchanged for tested frames; theoretical digest collisions possible. Actual Blender skinned mesh and named shape-animation tests passed. Isolated synthetic 120 poses x 1600 values: identical 120 distinct poses, Python tracemalloc peak 6,156,648 -> 17,226 bytes (99.72% reduction); 0.355 vs 0.346 sec in a single run, not a general speed claim. No full-render memory benchmark.

- `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.SignatureMemoryTests test_glb_preview.GLBPreviewTests.test_actual_animated_rig_fixed_camera test_glb_preview.GLBPreviewTests.test_actual_animated_named_morph_weights`: exit 0; 3 passed, 0 failed, 0 skipped, 19.505 s.
- Targeted local tests only, not whole-repository suite; no physical Android/PC or 4K/60fps benchmark. Temporary generated artifacts removed. No paid APIs.

## Next
Profile production-scale rig memory and long preview shot budgets.

Dedicated branch only; no main merge.
