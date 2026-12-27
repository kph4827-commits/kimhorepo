"""Integrated cinematic action, timed effects, and original sound."""
from pathlib import Path
from tempfile import TemporaryDirectory
from .cinematic import cinematic_frame
from .impact_timing import impact_envelope
from .spotlight import spotlight
from .sound_design import write_impacts
from .pipeline import render_frames
from .encode import encode_mp4
from .audio import mux_audio

def make_action_movie(destination,seconds=2,fps=24,width=640,height=360):
    if not 0<seconds<=60 or not 1<=fps<=60:raise ValueError("Invalid movie settings")
    hits=[i*2+.65 for i in range(int(seconds/2)+1) if i*2+.65<seconds]
    def render(i,t):
        frame=cinematic_frame(t,width,height)
        strength=max((impact_envelope(t,h) for h in hits),default=0)
        return spotlight(frame,(width/2,height*.63),width*.25,strength=strength*.65).tobytes()
    with TemporaryDirectory() as d:
        video=Path(d)/"silent.mp4";audio=Path(d)/"hits.wav"
        count=encode_mp4(render_frames(render,seconds,fps,width,height,128*1024**2,cpu_limit=2),video,width,height,fps)
        write_impacts(audio,hits,seconds)
        mux_audio(video,audio,destination)
    return count
