# quality development round 59 — 2026-12-29 KST

Base: 6eae6bf581233de4764d58d92200df28744c6ebf437e33581fa461ff4fcb7136

Optional worst-frame PSNR threshold using existing squared error reduction; only one log at end.

Focused tests: PYTHONPATH=.:tests python -m unittest -v test_frame_psnr_gate test_psnr_gate test_bad_frame_run

```
test_worst_frame_gate (test_frame_psnr_gate.FramePSNRGate.test_worst_frame_gate) ... ok
test_gates (test_psnr_gate.PSNRGate.test_gates) ... ok
test_run_gate (test_bad_frame_run.BadFrameRun.test_run_gate) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.005s

OK
```

Cross-branch integration (combined local sources, no merge):
```
test_render_direct_and_resume (test_direct_jobs_pipeline.DirectJobsPipeline.test_render_direct_and_resume) ... ok

----------------------------------------------------------------------
Ran 1 test in 6.331s

OK
DIRECT_JOBS frames=5 jobs=2 rendered=4 validated_geometries=4 bytes=4660 hits=2
```

Scope: targeted tests only, no full-suite, performance benchmark or subjective visual quality validation. PSNR self-reference verifies mechanics. Total-byte policy leaves already verified earlier jobs available for resume; not a transactional batch or temporary storage cap. Direct jobs contain render fields, not dialogue/transition contracts. Main unchanged.
