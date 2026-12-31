"""Synthetic external GPU adapter memory benchmark, not a hardware benchmark."""
from unittest.mock import patch
import tracemalloc
from video_engine.story_gpu_motion import _MotionCommand,_reference
from video_engine import story_gpu_motion_batch as mod

cmds=[_MotionCommand(str(j),24,tuple(str(x) for x in range(128)),tuple(x+j for x in range(128)),
    ("a",)*128,("b",)*128,32) for j in range(24)]
def submit(wires):return [_reference(c) for c in cmds]
def baseline():
    expected=[_reference(c) for c in cmds];raw=tuple(submit([c.wire() for c in cmds]))
    assert all(a==b for a,b in zip(raw,expected))
    return raw
def improved():
    with patch.object(mod,"_commands",return_value=cmds):
        return tuple(r["buffer"] for r in mod.iter_motion_gpu_batch_buffers(None,None,submit_batch=submit,
               max_batch_jobs=24,max_batch_bytes=24*24*128*4))
def measure(f):
    tracemalloc.start();out=f();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();return out,peak
if __name__=="__main__":
    for i in range(3):
        a,x=measure(baseline);b,y=measure(improved);assert a==b
        print(f"Same {sum(map(len,a))} output bytes, peak Python allocation baseline {x} vs new {y}, reduction {(x-y)/x:.1%}")
