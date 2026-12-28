# Attempt log retention
Use `retry_checkpointed_movie(..., attempt_log_dir=..., retention_keep=20)` to return read-only retention counts after successful publication. No automatic deletion is performed. The status may be unavailable if scanning exceeds its bound; video publication is not affected.

For explicit maintenance, stop every process writing to the directory, create a fresh plan using `plan_attempt_log_retention`, inspect candidates, then call `cleanup_attempt_logs` with default dry-run. Only after confirming the directory remains exclusive may an operator opt in to `apply=True, exclusive_access=True`. This is POSIX-only, does not guarantee atomic compare-and-unlink in a concurrently modified directory, and never treats active or unknown logs as finalized.
