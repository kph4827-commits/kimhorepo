"""Amplitude-driven mouth animation, not phoneme recognition."""
import wave
import numpy as np

def mouth_curve(path,fps=24):
    if fps<=0:raise ValueError("Invalid fps")
    with wave.open(str(path),"rb") as f:
        if f.getsampwidth()!=2 or f.getcomptype()!="NONE":raise ValueError("Expected PCM16 WAV")
        rate=f.getframerate();channels=f.getnchannels()
        samples=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(np.float32).reshape(-1,channels)/32768
    n=int(np.ceil(len(samples)*fps/rate))
    values=[]
    for i in range(n):
        chunk=samples[round(i*rate/fps):round((i+1)*rate/fps)]
        rms=float(np.sqrt(np.mean(chunk*chunk))) if chunk.size else 0
        values.append(min(1,rms*4))
    return values
