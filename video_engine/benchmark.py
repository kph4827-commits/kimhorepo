"""Measure streaming rendering throughput."""
from time import perf_counter

def benchmark_frames(frames):
    start=perf_counter()
    count=total=0
    for frame in frames:
        count+=1
        total+=len(frame)
    elapsed=perf_counter()-start
    return {"frames":count,"seconds":elapsed,"fps":count/elapsed if elapsed else 0,"bytes":total}
