# Auto development run 43 — quality

Base: 5000d951c56864345a4eae24986771c1a61052b50adc673888a77f42b67ec07c

Reuse temporal accumulator RGB array for luminance, two float32 channel buffers rather than full float32 RGB and temporaries. Exact level/report parity; three 1024x1024 frames tracemalloc peak 21472824 -> 11569287 bytes.

Tests: `PYTHONPATH=tests:. python -m unittest -v test_shared_luminance_rgb test_fused_inspection test_luminance_diagnostics` — 5 passed, 0 failed/skipped, 0.022 s, exit 0.
Shared overlay integration: `python -m unittest -v test_repeat_pose_pipeline` — 1 passed, 9.296 s, exit 0. Real 4-frame 96x96 H.264 at 24 fps; 4 -> 2 renders and PNG decodes, exact decoded comparison, luminance parity, block luma SSIM 1.0, 8-frame repeated clip assembly. No audio. Story fast-copy refinement independently retested after integration.

Allocation peaks are tracemalloc, not total RSS; timing sample is not a production benchmark. No complete regression, main merge, GPU/4K or PC/mobile sync performed. Next: longer scene sequences and targeted profiling on latest branch heads.
