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
from .impact_vfx import impact_overlay,duel_impact_events
from .duel_contact import duel_contacts

def make_duel(destination,seconds=4,preset="preview",blur_samples=1, *, extra_impacts=False, impact_seed=0, ik=False,contact_vfx=False,style="classic"):
    if not 0<seconds<=60 or not 1<=blur_samples<=8:raise ValueError("Invalid settings")
    if extra_impacts and contact_vfx:raise ValueError("Choose one impact mode")
    if style!="classic" and not contact_vfx:raise ValueError("Nonclassic styles require contact VFX")
    p=profile(preset)
    events=duel_impact_events(seconds,p.width,p.height,impact_seed)
    def scene(t):
        frame=duel_frame(t,p.width,p.height,ik=ik,contact_vfx=contact_vfx,style=style)
        return impact_overlay(frame,t,events) if extra_impacts else frame
    def render(i,t):
        return (scene(t) if blur_samples==1 else motion_blur(scene,t,p.fps,blur_samples)).tobytes()
    if contact_vfx:
        contacts=duel_contacts(p.width*2,p.height*2,ik,style=style)
        timed=[(i*2+event.phase,event.strength) for i in range(int(seconds/2)+1) for event in contacts if i*2+event.phase<seconds]
        hits=[t for t,_ in timed]
        gains=[.25+.75*strength for _,strength in timed]
    else:
        hits=[event.time for event in events]
        gains=None
    with TemporaryDirectory() as d:
        v=Path(d)/"video.mp4";a=Path(d)/"audio.wav"
        n=encode_mp4(render_frames(render,seconds,p.fps,p.width,p.height,128*1024**2,cpu_limit=p.workers),v,p.width,p.height,p.fps)
        if gains is None:write_impacts(a,hits,seconds)
        else:write_impacts(a,hits,seconds,gains=gains)
        mux_audio(v,a,destination)
    return n
