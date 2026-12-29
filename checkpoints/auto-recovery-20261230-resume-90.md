# Resume checkpoint 90 — 2026-12-30 KST
Parent: 753954d007751ef18a391bc9a576179033025284f36ec328aa8141824d1f6b5a

## Actual changes
Support explicit source offsets, overlapping bounded raw PCM span cache, mono-to-stereo or native stereo, integer pan balance and fades, no re-encoding video. Include exposure in visual cache identity and integrated test.

## Verification
- Immediate execution accepted for five existing tasks; inline scope implemented. Scheduling unchanged.
- Local role regression suite: 24 passed, zero failures; total 142 (31 render, 32 action, 29 quality, 24 recovery, 26 story). Command: PYTHONPATH=.:tests python -m unittest <available role tests>. Legacy test_decoded_quality.py excluded because partial checkout lacks camera dependency. Not full repo CI.
- Integrated command: PYTHONPATH=. python integration_tests/smoke_hd_stereo_source_slices.py after combining role snapshots. Blender CPU original dual-arm robot, 1920x1080 H.264 24 FPS 24 frames (1s), six jobs, cache hits [false,true,true,true,false,true], 4 rendered frames and 20 reused. Pixel-samples 16,588,800 vs nominal 99,532,800 (83.3% reduction on this repeated-pose fixture only). Assembly 2.019s, mux 1.682s, total 34.963s. AV start/end/duration offsets each 0ms; exact decoded video frames and timing compare passed. 48k stereo AAC, two overlapping nonmusical diagnostic cues with pans +300/-300 and gain 829/1000. Shared source read 12,000 sample frames uncached vs 8,000 cached (33.3% fewer), cache 16,000 bytes and byte-identical stereo WAV. 0 clipped PCM samples. Cue RMS 1744.23, L/R 1740.82/1747.64, outside RMS 0.120, peak 8249, four continuation seams passed. Temporary media deleted, no paid API. Not perceptual or lip-sync evaluation.
- Main unchanged; local assembled snapshot rather than full branch merge/CI. External PC/mobile uncommitted status unverified. Stereo pan is world coordinate balance only, not camera-accurate binaural audio.

## Next
Add scene-level gain policy and audio cue onset/offset gates with bounded latency diagnostics, extend cross-role integration coverage and controlled merge CI. Preserve default compatibility and no paid service.
