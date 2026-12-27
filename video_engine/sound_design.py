"""Original synthesized action sound effects, no external audio assets."""
import math,wave,random
from array import array

def write_impacts(path,hits,duration,rate=44100):
    if not 0<duration<=120 or not 8000<=rate<=48000:raise ValueError("Invalid audio settings")
    n=round(duration*rate)
    samples=[0.0]*n
    rng=random.Random(42)
    for hit in hits:
        if not 0<=hit<duration:raise ValueError("Invalid hit time")
        start=round(hit*rate)
        for i in range(min(round(.24*rate),n-start)):
            t=i/rate
            samples[start+i]+=.45*math.sin(2*math.pi*(85*t-70*t*t))*math.exp(-24*t)+.22*rng.uniform(-1,1)*math.exp(-45*t)
    pcm=array("h",(round(max(-1,min(1,v))*32767) for v in samples))
    import sys
    if sys.byteorder!="little":pcm.byteswap()
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,rate,0,"NONE","not compressed"))
        f.writeframes(pcm.tobytes())
    return n
