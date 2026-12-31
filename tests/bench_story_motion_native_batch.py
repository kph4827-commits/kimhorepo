"""Reproducible direct native-call benchmark (not renderer or hardware)."""
import statistics
import subprocess
import tempfile
import timeit
from pathlib import Path

from video_engine.story_gpu_motion import _MotionCommand
from video_engine.story_gpu_motion_native import NativeMotionBackend


def run():
    root=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as d:
        lib=Path(d)/"motion.so"
        subprocess.run(["cc","-std=c99","-O2","-Wall","-Wextra","-Werror","-shared","-fPIC",
                        str(root/"video_engine/native/story_motion_kernel.c"),"-o",str(lib)],check=True)
        native=NativeMotionBackend(lib)
        cast=tuple(str(i) for i in range(24))
        keys=("a"*64,)*len(cast)
        digests=("b"*64,)*len(cast)
        jobs=[_MotionCommand(str(i),12,cast,tuple(j+i for j in range(24)),keys,digests,32).wire()
              for i in range(192)]
        batches=[jobs[i:i+32] for i in range(0,len(jobs),32)]
        def single():return [native(cmd) for cmd in jobs]
        def batch():return [r for group in batches for r in native.submit_batch(group)]
        assert single()==batch()
        for label,func in (("single",single),("batch",batch)):
            ms=statistics.median(timeit.repeat(func,number=30,repeat=5))/30*1000
            print(label,round(ms,4),"ms")
        print("native invocations",len(jobs),"->",len(batches),"output",sum(len(r) for r in batch()),"bytes")


if __name__=="__main__":
    run()
