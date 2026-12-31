"""Bridge existing story motion wire commands to Kimho SIMT ALU/grid v1.

The core and scheduler are optional role-separated modules. Supply injected
implementations or use the shared modules after integration. Outputs keep
the original frame-major u32le ABI and exact outer batch verification.
"""
from dataclasses import dataclass
from .story_gpu_motion_native import NativeMotionBackend

@dataclass(frozen=True,slots=True)
class MotionSimtStats:
    commands:int
    workgroups:int
    active_lanes:int
    padded_lanes:int
    output_bytes:int
    max_inflight:int

class SimtMotionBackend:
    def __init__(self,executor=None,*,dispatcher=None,verifier=None,workers=1,max_batch_bytes=1024*1024):
        if type(workers) is not int or not 1<=workers<=8 or type(max_batch_bytes) is not int or not 4<=max_batch_bytes<=256*128*24*4:
            raise ValueError("Invalid SIMT motion backend budget")
        if executor is None:
            from .kimho_gpu_core import execute_u32
            executor=execute_u32
        if dispatcher is None:
            from .kimho_gpu_scheduler import dispatch_u32_grid
            dispatcher=dispatch_u32_grid
        if not callable(executor) or not callable(dispatcher) or (verifier is not None and not callable(verifier)):
            raise ValueError("Invalid SIMT motion backend")
        self.executor=executor;self.dispatcher=dispatcher;self.verifier=verifier
        self.workers=workers;self.max_batch_bytes=max_batch_bytes;self.last_stats=None

    def __call__(self,command):
        return self.submit_batch([command])[0]

    def submit_batch(self,commands):
        if not isinstance(commands,(tuple,list)) or not 1<=len(commands)<=256:
            raise ValueError("Invalid SIMT motion batch size")
        validated=[];total=0
        # Reuse the existing native v1 shape validator and snapshot every
        # command before any backend dispatch. No late invalid command may
        # trigger work for an otherwise-valid prefix.
        for cmd in commands:
            offsets,frames,lanes,groups,size=NativeMotionBackend._normalize(cmd,min_frames=1)
            total+=size
            if total>self.max_batch_bytes:raise ValueError("SIMT motion batch byte budget exceeded")
            validated.append((tuple(offsets),frames,lanes,groups,size))
        result=[];wg=active=padded=inflight=0
        for offsets,frames,lanes,groups,size in validated:
            count=len(offsets)
            def operands(i):
                frame,character=divmod(i,count)
                return offsets[character],frame
            raw=self.dispatcher("add",size//4,operands,executor=self.executor,verifier=self.verifier,
                lanes=lanes,max_output_bytes=size,workers=self.workers)
            plan=getattr(raw,"plan",None);buf=getattr(raw,"buffer",None);pending=getattr(raw,"max_inflight",None)
            if (type(buf) is not bytes or len(buf)!=size or getattr(plan,"invocations",None)!=size//4
                or getattr(plan,"lanes",None)!=lanes or getattr(plan,"groups",None)!=groups
                or getattr(plan,"padded_lanes",None)!=groups*lanes-size//4
                or getattr(plan,"output_bytes",None)!=size or type(pending) is not int
                or not 1<=pending<=min(self.workers,groups)):
                raise ValueError("Invalid SIMT motion dispatch report")
            result.append(buf);wg+=groups;active+=size//4;padded+=groups*lanes-size//4
            inflight=max(inflight,pending)
        self.last_stats=MotionSimtStats(len(result),wg,active,padded,total,inflight)
        return result
