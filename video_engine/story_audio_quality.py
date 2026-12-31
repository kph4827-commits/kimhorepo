"""Local post-mux dialogue sample-level verification (not speech quality)."""
from math import isfinite,log10,sqrt
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave
import numpy as np
from .story_voice import VoiceTrackResult

def inspect_story_audio_levels(movie,voice_track,*,max_rms_delta_db=2.,max_peak_delta_db=3.,silence_peak_dbfs=-60.):
    """Decode first audio stream as mono PCM16 and compare measured cue levels.

    Cues use pre-mux sample coordinates on the decoded stream. Missing cue
    samples fail; quiet AAC leakage in originally silent cues is tolerated up
    to silence_peak_dbfs. This assumes the dialogue stream starts at zero;
    it does not verify speech intelligibility or independent A/V alignment.
    """
    if not isinstance(voice_track,VoiceTrackResult) or not voice_track.output_levels_measured:raise ValueError("Measured voice manifest required")
    rate=voice_track.sample_rate;total=voice_track.total_samples
    if type(rate) is not int or not 8000<=rate<=48000 or type(total) is not int or not 0<total<=rate*3600:raise ValueError("Invalid voice duration")
    if not all(isfinite(v) for v in (max_rms_delta_db,max_peak_delta_db,silence_peak_dbfs)) or min(max_rms_delta_db,max_peak_delta_db)<0 or not -96<=silence_peak_dbfs<=0:raise ValueError("Invalid level thresholds")
    cues=voice_track.cues
    if not 1<=len(cues)<=10000:raise ValueError("Invalid cue count")
    last=0
    for cue in cues:
        if not last<=cue.start_sample<cue.end_sample<=total:raise ValueError("Invalid cue coordinates")
        last=cue.end_sample
        for v in (cue.output_rms_dbfs,cue.output_peak_dbfs):
            if v is not None and (not isfinite(v) or v>0):raise ValueError("Invalid reference level")
        if (cue.output_rms_dbfs is None)!=(cue.output_peak_dbfs is None):raise ValueError("Incomplete reference levels")
    rows=[]
    with TemporaryDirectory() as d:
        wav=Path(d)/"decoded.wav"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(movie),"-map","0:a:0","-ac","1","-ar",str(rate),
                        "-t",str(total/rate+.25),"-c:a","pcm_s16le",str(wav)],check=True,timeout=120)
        with wave.open(str(wav),"rb") as f:
            decoded=f.getnframes()
            for cue in cues:
                n=cue.end_sample-cue.start_sample
                row={"index":cue.index,"start_sample":cue.start_sample,"end_sample":cue.end_sample}
                if decoded<cue.end_sample:
                    rows.append(dict(row,passed=False,reason="missing_samples"));continue
                f.setpos(cue.start_sample);remaining=n;energy=0.;peak=0.
                while remaining:
                    chunk=np.frombuffer(f.readframes(min(8192,remaining)),dtype="<i2").astype(np.float64)
                    if not chunk.size:raise ValueError("Truncated decoded audio")
                    energy+=float(np.dot(chunk,chunk));peak=max(peak,float(np.max(np.abs(chunk))));remaining-=chunk.size
                rms=None if not energy else 20*log10(sqrt(energy/n)/32768)
                peak_db=None if not peak else 20*log10(peak/32768)
                if cue.output_peak_dbfs is None:
                    rd=pd=None;ok=peak_db is None or peak_db<=silence_peak_dbfs
                elif rms is None:
                    rd=pd=None;ok=False
                else:
                    rd=rms-cue.output_rms_dbfs;pd=peak_db-cue.output_peak_dbfs
                    ok=abs(rd)<=max_rms_delta_db and abs(pd)<=max_peak_delta_db
                rows.append(dict(row,passed=ok,reason="pass" if ok else "level_mismatch",
                    rms_dbfs=rms,peak_dbfs=peak_db,rms_delta_db=rd,peak_delta_db=pd))
    return {"passed":all(r["passed"] for r in rows),"decoded_samples":decoded,"sample_rate":rate,"cues":rows}

def story_audio_timing_report(stream,voice_track,decoded_samples,*,max_start_offset_ms=40.,max_duration_delta_ms=80.,max_decoded_shortfall_ms=80.,expected_playback_seconds=None):
    """Independently gate stream start, metadata duration and decoded coverage.

    A decoded length may be bounded by the level inspection; excess duration
    is assessed via stream metadata. Unknown boundaries fail explicitly.
    """
    from .av_alignment import _boundary
    if not isinstance(voice_track,VoiceTrackResult) or not 8000<=voice_track.sample_rate<=48000 or not 0<voice_track.total_samples<=voice_track.sample_rate*3600:raise ValueError("Invalid voice manifest")
    if any(type(x) not in (int,float) or not isfinite(x) or x<0 for x in (max_start_offset_ms,max_duration_delta_ms,max_decoded_shortfall_ms)):raise ValueError("Invalid timing tolerance")
    if decoded_samples is not None and (type(decoded_samples) is not int or decoded_samples<0):raise ValueError("Invalid decoded sample count")
    nominal=voice_track.total_samples/voice_track.sample_rate
    expected=nominal if expected_playback_seconds is None else expected_playback_seconds
    if type(expected) not in (int,float) or not isfinite(expected) or expected<=0 or expected+1/voice_track.sample_rate<nominal:raise ValueError("Invalid expected playback duration")
    reasons=[];start=duration=None
    boundary=_boundary(stream) if stream is not None else None
    if stream is None:reasons.append("audio_missing")
    elif boundary is None:reasons.append("audio_boundary_unknown")
    else:
        start=boundary[0]*1000;duration=(boundary[2]-expected)*1000
        if abs(start)>max_start_offset_ms:reasons.append("audio_start_offset")
        if abs(duration)>max_duration_delta_ms:reasons.append("audio_duration_difference")
    shortfall=None if decoded_samples is None else max(0.,(voice_track.total_samples-decoded_samples)/voice_track.sample_rate*1000)
    if shortfall is None:reasons.append("decoded_length_unknown")
    elif shortfall>max_decoded_shortfall_ms:reasons.append("decoded_audio_shortfall")
    return {"passed":not reasons,"reasons":reasons,"expected_duration_seconds":expected,"nominal_dialogue_seconds":nominal,
            "start_offset_ms":start,"duration_delta_ms":duration,"decoded_shortfall_ms":shortfall}

def inspect_story_audio_quality(movie,voice_track,*,timing_options=None,**level_options):
    """Combine timing and per-cue PCM level gates; neither masks the other."""
    import json
    args=["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=codec_type,start_time,duration","-of","json",str(movie)]
    meta=json.loads(subprocess.check_output(args,timeout=30))
    stream=next(iter(meta.get("streams",[])),None)
    levels=inspect_story_audio_levels(movie,voice_track,**level_options) if stream is not None else None
    timing=story_audio_timing_report(stream,voice_track,None if levels is None else levels["decoded_samples"],**(timing_options or {}))
    return {"passed":timing["passed"] and levels is not None and levels["passed"],"timing":timing,"levels":levels}


def inspect_story_movie_audio_quality(movie,result,*,timing_options=None,packet_options=None,**level_options):
    """Use known frame-rounded movie duration, while retaining nominal cue coverage."""
    from .story_movie import StoryMovieResult
    if not isinstance(result,StoryMovieResult) or result.voice_track is None or result.playback_duration_seconds is None:raise ValueError("Expected story movie result with measured dialogue")
    options=dict(timing_options or {})
    if "expected_playback_seconds" in options:raise ValueError("Playback duration comes from movie result")
    options["expected_playback_seconds"]=result.playback_duration_seconds
    report=inspect_story_audio_quality(movie,result.voice_track,timing_options=options,**level_options)
    if packet_options is not None:
        from .story_packet_quality import inspect_story_packets
        packets=inspect_story_packets(movie,**packet_options)
        report["packets"]=packets
        status="fail" if not report["passed"] or packets["status"]=="fail" else packets["status"]
        report["status"]=status;report["passed"]=status=="pass"
    return report
