"""Atomic identity-bearing story audio and packet QA report export."""
import hashlib,json,os,inspect
from dataclasses import asdict
from pathlib import Path
from tempfile import NamedTemporaryFile
from .story_audio_quality import inspect_story_movie_audio_quality,inspect_story_audio_levels,story_audio_timing_report
from .story_packet_quality import inspect_story_packets
from .story_movie import StoryMovieResult

def _digest(path,max_bytes):
    h=hashlib.sha256();size=0
    with path.open("rb") as f:
        while True:
            data=f.read(1024*1024)
            if not data:break
            size+=len(data)
            if size>max_bytes:raise ValueError("Movie exceeds report hash limit")
            h.update(data)
    return h.hexdigest(),size

def _policy(fn,options,exclude):
    params=inspect.signature(fn).parameters
    return {k:options.get(k,v.default) for k,v in params.items() if k not in exclude}

def write_story_quality_report(movie,result,destination,*,timing_options=None,packet_options=None,level_options=None,max_source_bytes=512*1024**2):
    """Inspect and atomically publish, including failed/inconclusive verdicts.

    Packet gate enabled by default here. Input is hashed before and after
    inspection; nominal cue manifest and effective numeric settings are saved.
    No source paths, dialogue text or audio are included.
    """
    if not isinstance(result,StoryMovieResult) or result.voice_track is None or result.playback_duration_seconds is None:raise ValueError("Expected story movie result with voice manifest")
    if type(max_source_bytes) is not int or not 1<=max_source_bytes<=2*1024**3:raise ValueError("Invalid source limit")
    source=Path(movie).resolve(strict=True);dest=Path(destination)
    if source==dest.resolve():raise ValueError("Report output aliases source")
    before=_digest(source,max_source_bytes)
    timing=dict(timing_options or {});levels=dict(level_options or {});packets=dict(packet_options or {})
    quality=inspect_story_movie_audio_quality(source,result,timing_options=timing,packet_options=packets,**levels)
    if _digest(source,max_source_bytes)!=before:raise ValueError("Movie changed during QA")
    policy={"levels":_policy(inspect_story_audio_levels,levels,{"movie","voice_track"}),
            "timing":_policy(story_audio_timing_report,{**timing,"expected_playback_seconds":result.playback_duration_seconds},{"stream","voice_track","decoded_samples"}),
            "packets":_policy(inspect_story_packets,packets,{"movie"})}
    payload={"schema_version":1,"report_type":"story_quality","source_sha256":before[0],"source_bytes":before[1],
             "frames":result.frames,"playback_duration_seconds":result.playback_duration_seconds,
             "voice_manifest":asdict(result.voice_track),"policy":policy,"result":quality}
    data=json.dumps(payload,indent=2,ensure_ascii=False,allow_nan=False)+"\n";tmp=None
    try:
        with NamedTemporaryFile(dir=dest.parent,suffix=".json",delete=False,mode="w",encoding="utf-8") as f:
            tmp=Path(f.name);f.write(data)
        os.replace(tmp,dest)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    return json.loads(data)
