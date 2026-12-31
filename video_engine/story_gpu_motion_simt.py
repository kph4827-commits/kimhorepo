"""Bridge existing story motion wire commands to Kimho SIMT ALU/grid v1.

The core and scheduler are optional role-separated modules. Supply injected
implementations or use the shared modules after integration. Outputs keep
the original frame-major u32le ABI and exact outer batch verification.
"""
from dataclasses import dataclass
from struct import Struct, iter_unpack
from .story_gpu_motion_native import NativeMotionBackend

def _matches_motion_buffer(buf, offsets):
    """Exact frame-major u32le comparison; no full reference buffer allocation."""
    count = len(offsets)
    if count < 8:
        return not any(v != offsets[i % count] + i // count
                       for i, (v,) in enumerate(iter_unpack("<I", buf)))
    # For wide casts, unpack a complete frame at once. Still compare every
    # value and stop at the first wrong frame, using only O(cast) scratch.
    row = Struct("<" + "I" * count)
    return all(actual == tuple(base + frame for base in offsets)
               for frame, actual in enumerate(row.iter_unpack(buf)))


@dataclass(frozen=True,slots=True)
class MotionSimtStats:
    """Logical commands/bytes; workgroups and lanes count actual dispatches."""
    commands:int
    workgroups:int
    active_lanes:int
    padded_lanes:int
    output_bytes:int
    max_inflight:int
    reused_commands:int=0

class SimtMotionBackend:
    def __init__(self,executor=None,*,dispatcher=None,verifier=None,workers=1,max_batch_bytes=1024*1024,reuse_identical=False,reuse_prefix=False,selected_executor=None,program_dispatcher=None,program_verifier=None):
        if type(reuse_identical) is not bool or type(reuse_prefix) is not bool:raise ValueError("Invalid SIMT reuse option")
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
        if ((selected_executor is None)!=(program_dispatcher is None)
            or (selected_executor is not None and not callable(selected_executor))
            or (program_dispatcher is not None and not callable(program_dispatcher))
            or (program_verifier is not None and (selected_executor is None or not callable(program_verifier)))):
            raise ValueError("Invalid selected program motion backend")
        self.selected_executor=selected_executor;self.program_dispatcher=program_dispatcher;self.program_verifier=program_verifier
        self.executor=executor;self.dispatcher=dispatcher;self.verifier=verifier
        self.workers=workers;self.max_batch_bytes=max_batch_bytes;self.last_stats=None
        # Opt-in cache is scoped to one batch only; reused buffers are immutable.
        self.reuse_identical=reuse_identical;self.reuse_prefix=reuse_prefix

    def __call__(self,command):
        return self.submit_batch([command])[0]

    def submit_batch(self,commands):
        """Reuse identical validated numeric commands only within this call.

        With prefix reuse, one longest frame-major buffer per offsets/lanes
        pair serves shorter commands in original order. Dispatches must be pure; cast IDs are metadata and
        never enter the numeric ABI. All byte budgets remain logical bounds.
        """
        self.last_stats=None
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
        result=[];wg=active=padded=inflight=reused=0;cache={};longest={};prefixes={}
        if self.reuse_prefix:
            for row in validated:
                key=(row[0],row[2])
                if key not in longest or row[1]>longest[key][1]:longest[key]=row
        for offsets,frames,lanes,groups,size in validated:
            requested=size
            key=(offsets,lanes) if self.reuse_prefix else (offsets,frames,lanes)
            if (self.reuse_identical or self.reuse_prefix) and key in cache:
                prefix_key=(key,requested)
                if prefix_key not in prefixes:prefixes[prefix_key]=cache[key][:requested]
                result.append(prefixes[prefix_key]);reused+=1;continue
            if self.reuse_prefix:offsets,frames,lanes,groups,size=longest[key]
            count=len(offsets)
            def operands(i):
                frame,character=divmod(i,count)
                return offsets[character],frame
            if self.selected_executor is None:
                raw=self.dispatcher("add",size//4,operands,executor=self.executor,verifier=self.verifier,
                    lanes=lanes,max_output_bytes=size,workers=self.workers)
            else:
                # ISA v1: add r2 = r0 + r1; remaining registers initialized to zero.
                def registers(i):
                    a,b=operands(i)
                    return (a,b,0,0,0,0,0,0)
                raw=self.program_dispatcher((2<<4|1<<10,),size//4,registers,
                    selected_executor=self.selected_executor,output_register=2,verifier=self.program_verifier,
                    lanes=lanes,max_output_bytes=size,workers=self.workers)
            plan=getattr(raw,"plan",None);buf=getattr(raw,"buffer",None);pending=getattr(raw,"max_inflight",None)
            fields=("invocations","lanes","groups","padded_lanes","output_bytes")
            if (type(buf) is not bytes or len(buf)!=size or any(type(getattr(plan,f,None)) is not int for f in fields)
                or getattr(plan,"invocations",None)!=size//4
                or getattr(plan,"lanes",None)!=lanes or getattr(plan,"groups",None)!=groups
                or getattr(plan,"padded_lanes",None)!=groups*lanes-size//4
                or getattr(plan,"output_bytes",None)!=size or type(pending) is not int
                or not 1<=pending<=min(self.workers,groups)):
                raise ValueError("Invalid SIMT motion dispatch report")
            # A direct caller must receive verified values even with caching and
            # selected execution disabled; metadata alone cannot authenticate data.
            if not _matches_motion_buffer(buf, offsets):
                raise ValueError("Invalid SIMT motion backend buffer")
            if self.reuse_identical or self.reuse_prefix:cache[key]=buf
            result.append(buf[:requested])
            if self.reuse_prefix or self.reuse_identical:prefixes[(key,requested)]=result[-1]
            wg+=groups;active+=size//4;padded+=groups*lanes-size//4
            inflight=max(inflight,pending)
        self.last_stats=MotionSimtStats(len(result),wg,active,padded,total,inflight,reused)
        return result
