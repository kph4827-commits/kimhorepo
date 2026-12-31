"""Synthetic CPU reference/SIMT validation benchmark; no GPU speed claim.

Run from the repository root: PYTHONPATH=. python tests/bench_story_motion_rows.py
"""
from statistics import median
from struct import iter_unpack, pack_into
from timeit import repeat
from video_engine.story_gpu_motion import _MotionCommand, _reference
from video_engine.story_gpu_motion_simt import _matches_motion_buffer


def prior_reference(cmd):
    raw=bytearray(cmd.invocations*4)
    count=len(cmd.offsets)
    for frame in range(cmd.frames):
        for character,base in enumerate(cmd.offsets):
            pack_into("<I",raw,(frame*count+character)*4,base+frame)
    return bytes(raw)


def prior_verify(raw,offsets):
    count=len(offsets)
    return not any(v!=offsets[i%count]+i//count for i,(v,) in enumerate(iter_unpack("<I",raw)))


def ms_per_1000(fn):
    return median(repeat(fn,number=1000,repeat=5))*1000


if __name__=="__main__":
    print("cast frames bytes reference_old_ms reference_new_ms verify_old_ms verify_new_ms (median of 5 x 1000 calls)")
    for n in (2,8,32,128):
        offsets=tuple(range(99000,99000+n))
        cmd=_MotionCommand("bench",24,tuple(str(i) for i in range(n)),offsets,(),(),32)
        raw=prior_reference(cmd)
        assert raw==_reference(cmd) and prior_verify(raw,offsets) and _matches_motion_buffer(raw,offsets)
        times=(ms_per_1000(lambda:prior_reference(cmd)),ms_per_1000(lambda:_reference(cmd)),
               ms_per_1000(lambda:prior_verify(raw,offsets)),ms_per_1000(lambda:_matches_motion_buffer(raw,offsets)))
        print(n,cmd.frames,len(raw),*(round(t,3) for t in times))
