"""Versioned bounded linear compute dispatch and u32 memory coalescing model.

Dispatches fixed-size masked workgroups into an injected synchronous ALU;
optional CPU worker threads overlap independent groups. It never allocates
full input operand arrays, and it publishes one ordered output only on success.
Hardware execution, if available later, must use the same versioned contract.
"""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from struct import Struct

SCHEDULER_VERSION=1
U32_MAX=0xffffffff

@dataclass(frozen=True,slots=True)
class GridPlan:
    invocations:int
    lanes:int
    groups:int
    padded_lanes:int
    output_bytes:int

@dataclass(frozen=True,slots=True)
class GridResult:
    buffer:bytes
    plan:GridPlan
    workers:int
    max_inflight:int

def plan_grid(invocations,lanes=32,max_output_bytes=32*1024*1024):
    if (type(invocations) is not int or invocations<1 or type(lanes) is not int or
        lanes not in (4,8,16,32,64,128,256) or type(max_output_bytes) is not int or
        not 4<=max_output_bytes<=256*1024*1024 or invocations>max_output_bytes//4):
        raise ValueError("Invalid compute grid or output budget")
    groups=(invocations+lanes-1)//lanes
    return GridPlan(invocations,lanes,groups,groups*lanes-invocations,invocations*4)

def contiguous_u32_transactions(invocations,*,base_byte=0,line_bytes=64):
    """Count aligned cache lines intersecting a contiguous u32 transfer.
    
    Analytical model, not observed cache hits or hardware bus transactions.
    """
    if (type(invocations) is not int or not 1<=invocations<=2**28 or
        type(base_byte) is not int or not 0<=base_byte<=2**48 or base_byte%4 or
        type(line_bytes) is not int or line_bytes not in (16,32,64,128,256)):
        raise ValueError("Invalid u32 memory transaction model")
    last=base_byte+invocations*4-1
    return last//line_bytes-base_byte//line_bytes+1

def dispatch_u32_grid(op,invocations,operand_at,*,executor,verifier=None,lanes=32,
                      max_output_bytes=32*1024*1024,workers=1):
    """Generate operands groupwise and return tightly packed LE uint32 output.

    operand_at(index) returns (u32,u32). Executor signatures follow ALU v1.
    No operand is requested for padding. Threaded executors/verifiers must be
    thread-safe and side-effect free. Any invalid result aborts the entire grid.
    At most workers groups are outstanding and each group is independently
    verifiable. Threads run on CPU; this is not a hardware GPU driver.
    """
    plan=plan_grid(invocations,lanes,max_output_bytes)
    if (not isinstance(op,str) or not op or not callable(operand_at) or not callable(executor)
        or (verifier is not None and not callable(verifier)) or type(workers) is not int or not 1<=workers<=8):
        raise ValueError("Invalid compute grid backend")
    def word(v):return type(v) is int and 0<=v<=U32_MAX
    out=bytearray(plan.output_bytes)
    full_mask=(1,)*lanes; prior=(0,)*lanes
    full_pack=Struct(f"<{lanes}I")
    tail=invocations%lanes
    tail_pack=Struct(f"<{tail}I") if tail else full_pack
    def prepare(group_id):
        start=group_id*lanes;n=min(lanes,invocations-start)
        a=[0]*lanes;b=[0]*lanes
        for j in range(n):
            row=operand_at(start+j)
            if not isinstance(row,(tuple,list)) or len(row)!=2 or not all(word(v) for v in row):
                raise ValueError("Invalid generated u32 operands")
            a[j],b[j]=row
        return start,n,tuple(a),tuple(b),full_mask if n==lanes else (1,)*n+(0,)*(lanes-n)
    def run(group):
        start,n,a,b,mask=group
        raw=executor(op,a,b,mask=mask,prior=prior)
        if (not isinstance(raw,(tuple,list)) or len(raw)!=lanes or any(not word(v) for v in raw)
            or any(raw[n:])):
            raise ValueError("Invalid compute grid result or padded lane write")
        raw=tuple(raw)
        if verifier is not None and raw!=tuple(verifier(op,a,b,mask=mask,prior=prior)):
            raise ValueError("Compute grid verification mismatch")
        return start,n,raw
    def emit(result):
        start,n,raw=result
        if n==lanes:full_pack.pack_into(out,start*4,*raw)
        else:tail_pack.pack_into(out,start*4,*raw[:n])
    if workers==1:
        for group in range(plan.groups):emit(run(prepare(group)))
    else:
        pending=deque()
        with ThreadPoolExecutor(max_workers=workers,thread_name_prefix="kimho-grid") as pool:
            try:
                for group in range(plan.groups):
                    if len(pending)==workers:emit(pending.popleft().result())
                    pending.append(pool.submit(run,prepare(group)))
                while pending:emit(pending.popleft().result())
            except BaseException:
                for future in pending:future.cancel()
                raise
    return GridResult(bytes(out),plan,workers,min(workers,plan.groups))
