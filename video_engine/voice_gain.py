"""Streaming PCM16 voice gain calculation and safe peak-limited application."""
from math import isfinite
import numpy as np

def voice_gain(stream,frames,*,target_rms_dbfs,peak_dbfs=-1.,max_gain_db=12.):
    """Estimate simple sample RMS, not integrated LUFS or speech-only loudness.

    Keep silence unchanged, cap positive gain and predicted sample peak.
    The caller supplies a validated mono PCM16 wave reader, rewound on return.
    """
    if not all(isfinite(v) for v in (target_rms_dbfs,peak_dbfs,max_gain_db)) or not (-60<=target_rms_dbfs<=0 and -30<=peak_dbfs<=0 and 0<=max_gain_db<=40):
        raise ValueError("Invalid voice gain thresholds")
    energy=peak=0.;remaining=frames
    stream.rewind()
    try:
        while remaining:
            n=min(remaining,8192);raw=stream.readframes(n)
            if len(raw)!=n*2:raise ValueError("Truncated voice clip")
            data=np.frombuffer(raw,dtype="<i2").astype(np.float64)
            energy+=float(np.square(data).sum());peak=max(peak,float(np.abs(data).max()))
            remaining-=n
    finally:stream.rewind()
    if not peak or not frames:return 1.
    rms=(energy/frames)**.5
    return min(32767*10**(target_rms_dbfs/20)/rms,32767*10**(peak_dbfs/20)/peak,10**(max_gain_db/20))

def apply_voice_gain(raw,gain):
    if gain==1:return raw
    data=np.frombuffer(raw,dtype="<i2").astype(np.float64)
    return np.clip(np.rint(data*gain),-32768,32767).astype("<i2").tobytes()
