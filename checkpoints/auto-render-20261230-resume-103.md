# render checkpoint 103 — 2026-12-30 KST

Base: 046f7ecaa899c9c31df74337efa88384c7f4e5211e2afa472e4be9427d729ad1
Branch: auto/render-20261227-1628
Manual start 11:06:57 KST. Existing hourly schedule unchanged. Compared main (behind 0), own HEAD, latest checkpoint, related open issues. PC/mobile local uncommitted changes not verified.

Changed: video_engine/glb_preview.py, tests/test_glb_preview.py.
Actual Blender animated triangle fixture with Smile morph, three distinct weights and >=2 RGB frames at 64x64/24fps H.264. Shape key values tracked without repeating vertex decode, bounded 4096 keys. Rig, orbit and PNG regressions remain green. This demonstrates deformation support, not a realistic face.

Executed: `PYTHONPATH=.:tests python -m unittest -v test_glb_preview` exit 0; 5 passed, 0 failed, 0 skipped; 9.115s unittest time. `python -m compileall -q eighthfive` exit 0. Shared smoke checks story→cache, region decode comparison and VFX envelope→story cue exit 0 (3 checks). Full branch suite and production 1080p/4K not verified. Temporary test assets removed. No paid API or model downloads.

Next: Use actual high-quality facial mesh adapter and expression sequence; target 1080p.
