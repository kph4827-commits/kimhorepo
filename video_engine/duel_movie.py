"""Export stylized duel with synchronized original impact audio."""
from pathlib import Path
from tempfile import TemporaryDirectory
from .anime_duel import duel_frame
from .render_profile import profile
from .motion_blur import motion_blur
from .pipeline import render_frames
from .encode import encode_mp4
from .sound_design import write_impacts
from .audio import mux_audio

def make_duel(destination,seconds=4,preset="preview",blur_samples=1):
    if not 0<seconds<=60 or not 1<=blur_samples<=8:raise ValueError("Invalid settings")
    p=profile(preset)
    def scene(t):return duel_frame(t,p.width,p.height)
    def render(i,t):
        return (scene(t) if blur_samples==1 else motion_blur(scene,t,p.fps,blur_samples)).tobytes()
    hits=[i*2+.65 for i in range(int(seconds/2)+1) if i*2+.65<seconds]
    with TemporaryDirectory() as d:
        v=Path(d)/"video.mp4";a=Path(d)/"audio.wav"
        n=encode_mp4(render_frames(render,seconds,p.fps,p.width,p.height,128*1024**2,cpu_limit=p.workers),v,p.width,p.height,p.fps)
        write_impacts(a,hits,seconds)
        mux_audio(v,a,destination,duration=n/p.fps)
    return n
