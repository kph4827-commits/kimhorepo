from time import monotonic

def track_frames(frames,total,callback,interval=.5):
    start=last=monotonic()
    count=0
    for frame in frames:
        yield frame
        count+=1
        now=monotonic()
        if now-last>=interval or count==total:
            elapsed=now-start
            rate=count/elapsed if elapsed else 0
            callback({"completed":count,"total":total,"fps":rate,"eta":max(0,total-count)/rate if rate else None})
            last=now
