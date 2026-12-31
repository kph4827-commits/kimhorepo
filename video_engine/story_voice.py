"""Build a timed dialogue track from explicitly supplied PCM voice clips."""
from dataclasses import dataclass,asdict
import json
from math import isfinite,log10
import numpy as np
from pathlib import Path
from tempfile import NamedTemporaryFile,TemporaryDirectory
import os
import wave
import subprocess
from .story_captions import story_captions
from .voice_gain import voice_gain,apply_voice_envelope

@dataclass(frozen=True)
class VoiceCueResult:
    index: int
    start_sample: int
    end_sample: int
    gain: float
    gain_cap_db: float
    attack_samples: int
    release_samples: int
    target_rms_dbfs: float | None = None
    output_rms_dbfs: float | None = None
    output_peak_dbfs: float | None = None

@dataclass(frozen=True)
class VoiceTrackResult:
    sample_rate: int
    total_samples: int
    clips: int
    voiced_samples: int
    gains: tuple[float,...] = ()
    cues: tuple[VoiceCueResult,...] = ()
    output_levels_measured: bool = False

def write_dialogue_track(story,clips,destination,*,sample_rate=16000,resample=False,target_rms_dbfs=None,peak_dbfs=-1.,max_gain_db=12.,voice_fade_ms=0.,voice_release_ms=None,cue_fades=None,cue_gain_caps_db=None,cue_target_rms_dbfs=None,measure_output_levels=False):
    """One local mono 16-bit WAV per caption, keyed by zero-based cue index.

    Place clips at cue starts, reject clips exceeding cue windows, and pad
    intentional gaps with silence. Optional local FFmpeg normalization accepts
    stereo or different-rate PCM16 WAV inputs. No TTS or speech recognition.
    A caller must supply the actual voices and corresponding timings.
    voice_release_ms overrides the symmetric fade duration at the trailing edge;
    both edge durations independently cap at half the clip length.
    cue_gain_caps_db may only lower the global normalization gain cap.
    cue_target_rms_dbfs overrides the global target per cue (sample RMS, not LUFS).
    Returned cue manifest uses normalized sample coordinates, not source paths.
    Optional output levels measure post-fade PCM16, relative to 32768; silent
    levels are null and the result records whether measurement was enabled.
    """
    if not isfinite(voice_fade_ms) or not 0<=voice_fade_ms<=100:raise ValueError("Invalid voice fade duration")
    if voice_release_ms is not None and (not isfinite(voice_release_ms) or not 0<=voice_release_ms<=100):raise ValueError("Invalid voice release duration")
    if type(max_gain_db) not in (int,float) or not isfinite(max_gain_db) or not 0<=max_gain_db<=40:raise ValueError("Invalid voice gain cap")
    if target_rms_dbfs is not None and (not all(isfinite(v) for v in (target_rms_dbfs,peak_dbfs,max_gain_db)) or not (-60<=target_rms_dbfs<=0 and -30<=peak_dbfs<=0 and 0<=max_gain_db<=40)):
        raise ValueError("Invalid voice gain thresholds")
    if type(measure_output_levels) is not bool:raise ValueError("Invalid output level option")
    if type(resample) is not bool:raise ValueError("Invalid resampling option")
    if type(sample_rate) is not int or not 8000<=sample_rate<=48000:raise ValueError("Invalid sample rate")
    if not isfinite(story.duration) or not 0<story.duration<=3600:raise ValueError("Unsupported story duration")
    cues=story_captions(story)
    overrides={} if cue_fades is None else dict(cue_fades)
    for i,pair in overrides.items():
        if type(i) is not int or not 0<=i<len(cues) or not isinstance(pair,(tuple,list)) or len(pair)!=2 or any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=100 for v in pair):
            raise ValueError("Invalid cue fade override")
    caps={} if cue_gain_caps_db is None else dict(cue_gain_caps_db)
    for i,cap in caps.items():
        if type(i) is not int or not 0<=i<len(cues) or type(cap) not in (int,float) or not isfinite(cap) or not 0<=cap<=40:
            raise ValueError("Invalid cue gain cap")
    targets={} if cue_target_rms_dbfs is None else dict(cue_target_rms_dbfs)
    for i,target in targets.items():
        if type(i) is not int or not 0<=i<len(cues) or type(target) not in (int,float) or not isfinite(target) or not -60<=target<=0:
            raise ValueError("Invalid cue RMS target")
    if targets and (not isfinite(peak_dbfs) or not -30<=peak_dbfs<=0):raise ValueError("Invalid voice peak cap")
    mapping=dict(clips)
    if any(type(k) is not int for k in mapping) or set(mapping)!=set(range(len(cues))):
        raise ValueError("Supply exactly one WAV per caption")
    total=round(story.duration*sample_rate)
    dest=Path(destination).resolve();plans=[]
    if resample:
        # Only explicitly supplied clips are read. Normalize within a private
        # temporary directory and validate exact output lengths again.
        with TemporaryDirectory(dir=dest.parent) as d:
            normalized={}
            for i,cue in enumerate(cues):
                src=Path(mapping[i]).resolve(strict=True)
                if src==dest:raise ValueError("Voice source equals destination")
                with wave.open(str(src),"rb") as f:
                    channels,width,rate,kind,frames=(f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getcomptype(),f.getnframes())
                if channels not in (1,2) or width!=2 or kind!="NONE" or not 8000<=rate<=192000:
                    raise ValueError("Expected mono/stereo PCM16 WAV")
                start=round(cue.start_ms*sample_rate/1000);end=min(total,round(cue.end_ms*sample_rate/1000))
                if not 0<round(frames*sample_rate/rate)<=end-start:raise ValueError(f"Voice clip {i} exceeds cue or is empty")
                if channels==1 and rate==sample_rate:normalized[i]=src
                else:
                    output=Path(d)/f"cue-{i}.wav"
                    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(src),"-map","0:a:0",
                        "-ac","1","-ar",str(sample_rate),"-c:a","pcm_s16le",str(output)],check=True,timeout=120)
                    normalized[i]=output
            return write_dialogue_track(story,normalized,dest,sample_rate=sample_rate,target_rms_dbfs=target_rms_dbfs,peak_dbfs=peak_dbfs,max_gain_db=max_gain_db,voice_fade_ms=voice_fade_ms,voice_release_ms=voice_release_ms,cue_fades=overrides,cue_gain_caps_db=caps,cue_target_rms_dbfs=targets,measure_output_levels=measure_output_levels)

    for i,cue in enumerate(cues):
        src=Path(mapping[i]).resolve(strict=True)
        if src==dest:raise ValueError("Voice source equals destination")
        start=round(cue.start_ms*sample_rate/1000)
        end=min(total,round(cue.end_ms*sample_rate/1000))
        with wave.open(str(src),"rb") as f:
            if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getcomptype())!=(1,2,sample_rate,"NONE"):
                raise ValueError("Expected mono 16-bit PCM WAV at requested rate")
            frames=f.getnframes()
        if not 0<frames<=end-start:raise ValueError(f"Voice clip {i} exceeds cue or is empty")
        attack,release=overrides.get(i,(voice_fade_ms,voice_release_ms))
        plans.append((i,src,start,frames,attack,release,min(max_gain_db,caps.get(i,max_gain_db)),targets.get(i,target_rms_dbfs)))
    tmp=None;cursor=voiced=0;gains=[];manifest=[]
    def silence(out,count):
        while count:
            n=min(count,8192);out.writeframesraw(bytes(n*2));count-=n
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".wav",delete=False) as f:tmp=Path(f.name)
        with wave.open(str(tmp),"wb") as out:
            out.setparams((1,2,sample_rate,0,"NONE","not compressed"))
            for i,src,start,frames,attack,release,cap,target in plans:
                if start<cursor:raise ValueError("Voice clip overlap")
                silence(out,start-cursor)
                with wave.open(str(src),"rb") as f:
                    if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getcomptype(),f.getnframes())!=(1,2,sample_rate,"NONE",frames):
                        raise ValueError("Voice clip changed during export")
                    gain=1. if target is None else voice_gain(f,frames,target_rms_dbfs=target,peak_dbfs=peak_dbfs,max_gain_db=cap)
                    gains.append(gain)
                    attack_samples=min(round(attack*sample_rate/1000),frames//2);release_samples=min(round((attack if release is None else release)*sample_rate/1000),frames//2)
                    remaining=frames;energy=peak=0.
                    while remaining:
                        n=min(remaining,8192);data=f.readframes(n)
                        if len(data)!=n*2:raise ValueError("Truncated voice clip")
                        processed=apply_voice_envelope(data,gain,offset=frames-remaining,total_samples=frames,fade_samples=round(attack*sample_rate/1000),release_samples=None if release is None else round(release*sample_rate/1000))
                        if measure_output_levels:
                            samples=np.frombuffer(processed,dtype="<i2").astype(np.float64)
                            energy+=float(np.square(samples).sum());peak=max(peak,float(np.abs(samples).max()))
                        out.writeframesraw(processed);remaining-=n
                    rms_db=20*log10((energy/frames)**.5/32768) if measure_output_levels and energy else None
                    peak_db=20*log10(peak/32768) if measure_output_levels and peak else None
                    manifest.append(VoiceCueResult(i,start,start+frames,gain,cap,attack_samples,release_samples,target,rms_db,peak_db))
                cursor=start+frames;voiced+=frames
            silence(out,total-cursor)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return VoiceTrackResult(sample_rate,total,len(plans),voiced,tuple(gains),tuple(manifest),measure_output_levels)

def write_voice_manifest(result,destination):
    """Atomically serialize only numeric cue processing metadata, no media/paths."""
    if not isinstance(result,VoiceTrackResult):raise TypeError("Expected voice track result")
    payload={"schema_version":1,**asdict(result)}
    encoded=json.dumps(payload,allow_nan=False,indent=2)+"\n"
    destination=Path(destination);tmp=None
    try:
        with NamedTemporaryFile(dir=destination.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(encoded)
        os.replace(tmp,destination)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return json.loads(encoded)
