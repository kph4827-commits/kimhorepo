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

def apply_voice_envelope(raw,gain,*,offset,total_samples,fade_samples,release_samples=None):
    """Apply gain and independent linear attack/release fades using absolute sample indices.

    Clamp requested duration to half the clip, preserve sample count, and apply
    a zero sample on each enabled edge when at least two samples exist.
    Release defaults to the attack duration for backward compatibility.
    """
    if type(offset) is not int or type(total_samples) is not int or type(fade_samples) is not int or offset<0 or total_samples<1 or fade_samples<0:
        raise ValueError("Invalid fade settings")
    if release_samples is None:release_samples=fade_samples
    if type(release_samples) is not int or release_samples<0:raise ValueError("Invalid release settings")
    if len(raw)%2 or offset+len(raw)//2>total_samples:raise ValueError("Invalid PCM range")
    attack=min(fade_samples,total_samples//2);release=min(release_samples,total_samples//2)
    if not (attack or release):return apply_voice_gain(raw,gain)
    data=np.frombuffer(raw,dtype="<i2").astype(np.float64)
    positions=np.arange(offset,offset+len(data),dtype=np.float64)
    envelope=np.ones(len(data),dtype=np.float64)
    if attack:envelope=np.minimum(envelope,positions/attack)
    if release:envelope=np.minimum(envelope,(total_samples-1-positions)/release)
    return np.clip(np.rint(data*gain*np.maximum(0.,envelope)),-32768,32767).astype("<i2").tobytes()
