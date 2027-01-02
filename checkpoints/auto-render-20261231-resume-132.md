# render checkpoint 132 — 2026-12-31 KST

Base: 5b50d5e58362c5d540f219bcc3d413adbfcf0a7adb80d2566937efe904600d04
Branch: auto/render-20261227-1628

## Implemented / optimization
Opt-in portable CPU 3x3 median denoise during existing private PNG validation. Keeps original asset/framing, ray sample count and output format; filters and validates same inode once for duplicate hardlinks (3 paths, 2 filtered/validated files). Copies independent. Actual 64x64 1-sample render vs 16-sample reference: MAE 2.14461 -> 1.72762 (19.44% reduction on this fixture only). Median filtering can soften detail; default false. No general visual quality or wall-clock improvement claim.

## Actual validation
`PYTHONPATH=tests:. python -m unittest -v test_glb_preview.StaticFrameReuseTests.test_denoise_setting_preflight test_glb_preview.StaticFrameReuseTests.test_cpu_denoise_preserves_geometry_and_sample_budget test_glb_preview.StaticFrameReuseTests.test_png_validation_skips_only_shared_private_inode test_glb_preview.StaticFrameReuseTests.test_denoise_validates_and_filters_hardlinked_frame_once`

Final rerun: 4/4 passed, 0 failed, 0 skipped, 10.478s; exit 0. Earlier native Cycles denoise attempt failed (1 error, Blender 4.3.2 lacks OpenImageDenoise support); diagnostic confirmed, replaced with portable Pillow CPU filter and reran. `python -m compileall -q dec31third` exit 0 after fix.

## Changed files
- video_engine/glb_preview.py
- tests/test_glb_preview.py

## Next
Cross-branch actual rig and frame assembly tests using opt-in CPU filter; textured humanoid, 1080p/4K, GPU and PC/mobile sync untested. No paid API. No main modification. Unrelated full suites omitted.
