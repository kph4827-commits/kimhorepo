# Kimho AI render checkpoint 141 — coordinated immediate run 156

Date 2026-12-31 (Asia/Seoul). Exact parent remote SHA: `683a321bf1d4add60ee0a9b120ff055b1c3cc208ea7c5775bbeb9bf2cf375372`. Branch: `auto/render-20261227-1628`.

## Actual source work
Native C99 lane-local execution for sparse masks (<=25% active, n>=16 and >=4 instructions), one predecode, liveness-based load and writeback. Dense/short programs retain vector-major fallback; early return for all inactive masks after full validation. 75 program/mask shape parity cases. The initial pure lane-local path regressed dense CPU timing, so hybrid dispatch preserves the dense path.

- `video_engine/native/kimho_u32_core.c`
- `tests/test_kimho_gpu_program.py`

## Executed tests (final versions)
```text
COMMAND: PYTHONPATH=cycle156/render:cycle156/render/tests:dev-run/render:dev-run/render/tests python -m unittest -v test_kimho_gpu_core test_kimho_gpu_program test_impulse_denoise
Ran 11 tests in 2.007s
OK
Lane-local register bank parity: 75 program/mask shapes; read-before-write and inactive lanes verified
EXIT=0
```
63 targeted tests across five roles passed, one cross-role integration passed, compileall successful. Related previous fixtures from dev-run were used as overlay; unrelated full regression was not repeated. The actual changed sources and direct tests began from current fetched remote revisions.

## Benchmark and integration
```text
Native sparse lane-local (32/256 active): median 7 x 200 ABI calls incl same reset, 2.495 -> 0.719 ms, exact bank; modeled external bank reads/writes 6144 -> 480 (not hardware measured)
Native dense vector fallback (256/256 active): median 7 x 200 ABI calls 2.877 -> 2.404 ms, exact bank
Sparse INT8 64x64x64: median 7 CPU runs 11.031 -> 1.014 ms; tiles 64 -> 4, 60 skipped, output bytes 16384 unchanged
Native story motion: MotionSimtStats(commands=3, workgroups=7, active_lanes=48, padded_lanes=8, output_bytes=192, max_inflight=2, reused_commands=0)
Story prefix integration: MotionSimtStats(commands=3, workgroups=3, active_lanes=22, padded_lanes=2, output_bytes=112, max_inflight=2, reused_commands=2)
Fused program integration: 6 groups, 192 bytes
Sparse tensor integration: 48 zero tiles skipped across 24 frames; depth-only parity verified
Raster/encode: 24 distinct 64x64 frames, 24fps, candidate pixels 4608 covered samples 2304 MP4 bytes 2567 dark spans []
Actual allocation peak bytes: 1451805 -> 134772 reduction 90.7% equal output bytes 65540 1-worker seconds (materialized/generated) 0.0787 0.0798 4-worker exact parity 129 groups, max pending 4 modeled 64-byte contiguous lines 1025
Cross-role integration seconds 0.586
```
CPU measurements only. Register bank read/write count is an instruction-level model, not measured hardware traffic; depth-only removes RGB output rather than retaining identical color output. Sparse tensor result exact for measured inputs, gains depend on sparsity. Timings local, median of 7 runs; the memory comparison is materialized vs streamed in this run, not a comparison to 155. Synthetic 64x64, 24 frames, not commercial 3D quality; test clip/binary temporary and cleaned.

Integration: `PYTHONPATH=cycle156/render:cycle156/action:cycle156/quality:cycle156/recovery:cycle156/story:dev-run/story:dev-run/quality python cycle156/story/tests/integration/verify_kimho_gpu_pipeline.py --core-source cycle156/render/video_engine/native/kimho_u32_core.c`.

## Provenance and next steps
Independent implementation from existing Kimho open project contracts and standard algorithms (liveness, SIMD work groups, barycentric interpolation, sparse zero proof and prefix reuse), Python standard library and C99; NumPy/Pillow/FFmpeg existing free testing dependencies, no external source copied or redistributed, no paid APIs. Preserve existing license obligations. No actual GPU/FPGA or installed RTL simulator/synthesis tools. Continue reviewed integration and RTL validation when available. Separate role branches; do not modify main or force push. No new trained character model or commercial 3D quality claim.
