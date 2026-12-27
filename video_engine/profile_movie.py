"""Profile-driven cinematic rendering with optional temporal blur."""
from .render_profile import profile
from .cinematic import cinematic_frame
from .motion_blur import motion_blur
from .pipeline import render_frames
from .encode import encode_mp4

def render_profile_movie(destination,seconds=2,preset="balanced",blur_samples=1):
    if not 0<seconds<=60 or not 1<=blur_samples<=8:raise ValueError("Invalid settings")
    p=profile(preset)
    def scene(t):
        return cinematic_frame(t,p.width,p.height,p.supersampling)
    def render(i,t):
        frame=scene(t) if blur_samples==1 else motion_blur(scene,t,p.fps,blur_samples)
        return frame.tobytes()
    frames=render_frames(render,seconds,p.fps,p.width,p.height,128*1024**2,cpu_limit=p.workers)
    return encode_mp4(frames,destination,p.width,p.height,p.fps)
