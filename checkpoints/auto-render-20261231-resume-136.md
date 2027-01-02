# render follow-up — 2026-12-31 KST

- Base: 29a5a4699dc5908defdd27727b94f0ca6096eba983d182a59439c125ef17cf92
- Source/API: publish explicit GLB_CHARACTER_PREVIEW_CONTRACT_VERSION=2; procedural generator can fail before rendering rather than cache old hidden-helper framing under new profile. Regression asserts contract alongside actual rig mesh/ground check.
- Test: `PYTHONPATH=tests:. python -m unittest -v test_glb_preview.GLBPreviewTests.test_actual_animated_rig_fixed_camera test_glb_preview.GLBPreviewTests.test_preflight_rejects_bad_identity_and_external` — 2 passed, 0 failed/skipped, 8.167s, exit 0; py_compile success.
- Representative HD still: local original generated guardian GLB, Blender 4.3.2 CPU, 1920x1080 at 4 samples with dramatic lighting, median denoise, explicit pixel-samples budget 8294400, raw RGB budget 6220800, ground Z=0, fit margin >=0.12. Output 2777002 PNG bytes, visible mesh 1/11292 vertices, 1 excluded hidden bone helper. Exit 0, visually inspected: stylized robot visibly grainy at low ray budget, not commercial-quality image. This was a still, NOT a 1080p motion clip. Test assets retained only temporarily until turn verification.
- Next: validated native denoiser or adaptive CPU quality, authored textures, 1080p animation with sufficient budget. No paid API, no GPU/full suite/PC-mobile working tree validation.
