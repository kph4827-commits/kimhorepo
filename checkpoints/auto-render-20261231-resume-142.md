# Kimho AI render checkpoint 142 — coordinated immediate run 157

Date: 2026-12-31 (Asia/Seoul). Exact parent remote SHA: `87f6812ce261670c0261dd7b8b861812a071c60a66e10a63994c5d36452f075a`. Branch: `auto/render-20261227-1628`.

## Actual implementation
New selected-register C99 ABI and Python wrapper use backward liveness in pure register ISA. All instructions prevalidated even dead code; input bank read-only, masked lanes preserve selected register. 288 selection/mask/program cases plus legacy tests. Benchmark 64 instructions with 3 live, 256 lanes: returned words 2048->256; Python tracemalloc peak 131110->47900 bytes. Native selected route optional.
- `video_engine/native/kimho_u32_core.c`
- `video_engine/kimho_gpu_core.py`
- `tests/test_kimho_gpu_program.py`

## Executed tests
```text
COMMAND: PYTHONPATH=cycle157/render:cycle157/render/tests:dev-run/render:dev-run/render/tests python -m unittest -v test_kimho_gpu_core test_kimho_gpu_program test_impulse_denoise
Ran 12 tests in 2.312s
OK
Selected register parity: 288 program/mask/register cases; output words 8N -> N
EXIT=0
```
70 targeted regression tests across five roles passed, one cross-role integration passed; compileall succeeded. Unrelated full regression not repeated; fixtures from the previously verified dev-run overlay were used. Actual changed source and direct tests fetched from current remote revision.

## Local benchmark and integration
```text
Selected register 64 instructions (3 live), 256 lanes: full/selected median 9 CPU runs 0.485 -> 0.465 ms; Python allocation peak 131110 -> 47900 bytes; logical returned words 2048 -> 256; exact selected values (timed verification disabled, separate reference checked)
Native INT8 tile 32x128x32: Python reference -> C99 median 9 CPU calls 6.863 -> 0.052 ms; identical 4096 output bytes. Full matmul keeps independent Python verification, so this is tile-only not full inference speed.
Native story motion: MotionSimtStats(commands=3, workgroups=7, active_lanes=48, padded_lanes=8, output_bytes=192, max_inflight=2, reused_commands=0)
Story prefix integration: MotionSimtStats(commands=3, workgroups=3, active_lanes=22, padded_lanes=2, output_bytes=112, max_inflight=2, reused_commands=2)
Fused program integration: 6 groups, 192 bytes
Tensor integration: 96 verified tiles native C99 48 zero tiles skipped; depth-only parity verified
3D perspective integration: 96 projected tilted camera-space triangles across 24 frames
Raster/encode: 24 distinct 64x64 frames, 24fps, candidate pixels 7572 covered samples 3596 MP4 bytes 2893 dark spans []
Actual allocation peak bytes: 1451453 -> 134772 reduction 90.7% equal output bytes 65540 1-worker seconds (materialized/generated) 0.0722 0.0615 4-worker exact parity 129 groups, max pending 4 modeled 64-byte contiguous lines 1025
Cross-role integration seconds 0.799
```
CPU timings are sample medians of 9 isolated calls on same machine. Selected outputs measured for a dead-code-heavy workload, full register bank is intentionally not returned. C tile benchmark excludes higher-level independent Python verification (still enabled in full matmul). Python allocation comparison for streamed grid is same-run materialized vs streamed, not change from previous cycle. 64x64 24-frame synthetic perspective graphics validates mathematical 3D pipeline, not high-quality character animation. Test binaries and clip cleaned after verification.

Integration command: `PYTHONPATH=cycle157/render:cycle157/action:cycle157/quality:cycle157/recovery:cycle157/story:dev-run/story:dev-run/quality python cycle157/story/tests/integration/verify_kimho_gpu_pipeline.py --core-source cycle157/render/video_engine/native/kimho_u32_core.c --tensor-source cycle157/recovery/video_engine/native/kimho_i8_tile.c`.

## Provenance and next steps
Independent source implementation from existing Kimho APIs and established backward liveness, pinhole/frustum clipping, signed integer dot product algorithms. Python stdlib/C99; NumPy/Pillow/FFmpeg existing free external verification dependencies. No third-party source copied/redistributed or paid API. Preserve existing project/dependency license obligations. No physical GPU/FPGA and no RTL simulator/synthesis tool detected. Next: perspective-correct attributes and mesh rig integration, validated RTL when tools available; review cross-role branch integration before main merge. Main and other branches unchanged; no force update.
