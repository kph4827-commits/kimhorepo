# quality development round 73
Base: f3c440a61d953978654978652bd4267fe484dad5781e4788c06d9735dc555211

Opt-in seam-prefix scan: 10 -> 4 decoded frame yields in unit test, same seam measurements; report labels incomplete scan.
Changed: video_engine/decoded_quality.py, tests/test_seam_prefix.py.

Focused test command (exit 0): PYTHONPATH=.:tests /usr/bin/python3 -m unittest -v test_seam_prefix test_sparse_seam_conversion test_seam_roi_buffer

```
test_early_stop_and_close (test_seam_prefix.SeamPrefix.test_early_stop_and_close) ... ok
test_invalid_empty (test_seam_prefix.SeamPrefix.test_invalid_empty) ... ok
test_only_adjacent_frames_converted (test_sparse_seam_conversion.SparseSeams.test_only_adjacent_frames_converted) ... ok
test_region_and_buffer (test_seam_roi_buffer.SeamROI.test_region_and_buffer) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.011s

OK
```

Cross-branch actual Blender/FFmpeg integration (exit 0): PYTHONPATH=run_1:run_2:run_3:run_4:run_5:run_4/integration_tests /usr/bin/python3 -m unittest -v test_packed_orbit_split
```
test_split_smooth_orbit (test_packed_orbit_split.PackedOrbitSplit.test_split_smooth_orbit) ... ok

----------------------------------------------------------------------
Ran 1 test in 7.987s

OK
PACKED_ORBIT_SPLIT clips=2 frames=4 seam_change=0.094987 prefix_frames=3 angles=-70.00..-93.33 -> -136.67..-160.00
```

Two 2-frame 64x64 clips actually rendered, verified, assembled 4 frames. Seam metric .094987 exceeds default .08; integration uses permissive 1.0 threshold solely to verify functional pipeline, not visual-quality pass. Prefix scan verifies no tail. Packed orbit input opt-in; smooth easing may have small motion near endpoints. Full regression, main merge, high-res/commercial quality/whole-system benchmark not run. Next: adaptive seam smoothing and test default threshold on a longer preview. No paid API.
