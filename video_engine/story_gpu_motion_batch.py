"""Bounded batch dispatch preserving legacy exact motion buffer verification."""
from .story_gpu_motion import _commands, _reference


def iter_motion_gpu_batch_buffers(compact,dispatch_plan,*,submit_batch=None,lanes=32,
        max_output_bytes=32*1024*1024,max_job_bindings=65536,
        max_batch_jobs=32,max_batch_bytes=1024*1024):
    """Submit bounded batches; each batch is fully verified before any yield.

    External callable receives a list of wire commands and returns an ordered
    list/tuple of byte buffers. Invalid backend responses abort; no retry or
    fallback after side effects. Without a backend, use the CPU reference.
    """
    if submit_batch is not None and not callable(submit_batch):
        raise ValueError("Invalid motion batch backend")
    if (type(max_batch_jobs) is not int or not 1<=max_batch_jobs<=256
            or type(max_batch_bytes) is not int or not 1<=max_batch_bytes<=256*128*24*4):
        raise ValueError("Invalid motion batch budget")
    commands=_commands(compact,dispatch_plan,lanes,max_output_bytes,max_job_bindings)
    # Check every command before calling any external code.
    if any(c.invocations*4>max_batch_bytes for c in commands):
        raise ValueError("Single motion command exceeds batch byte budget")
    start=0
    while start<len(commands):
        end=start
        size=0
        while end<len(commands) and end-start<max_batch_jobs:
            n=commands[end].invocations*4
            if size+n>max_batch_bytes:break
            size+=n
            end+=1
        batch=commands[start:end]
        expected=[_reference(cmd) for cmd in batch]
        raw=expected if submit_batch is None else submit_batch([cmd.wire() for cmd in batch])
        if not isinstance(raw,(list,tuple)) or len(raw)!=len(batch):
            raise ValueError("Invalid motion batch response count")
        # Snapshot this list: a caller may retain and mutate its reference between yields.
        raw=tuple(raw)
        # Do not expose any result from a failed batch, including its valid prefix.
        for cmd,actual,reference in zip(batch,raw,expected):
            if type(actual) is not bytes or actual!=reference:
                raise ValueError("Invalid motion batch backend buffer: "+cmd.job_id)
        for cmd,buffer in zip(batch,raw):
            yield {"job_id":cmd.job_id,"character_ids":list(cmd.character_ids),
                   "frames":cmd.frames,"backend":"cpu_reference" if submit_batch is None else "external_batch",
                   "buffer":buffer}
        start=end
