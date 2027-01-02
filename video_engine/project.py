"""End-to-end image sequence movie generation."""
from PIL import Image
from .camera import camera_view
from .effects import crossfade, vignette, vignette_tiled
from .composite import grade
from .pipeline import render_frames
from .render_budgeted import render_budgeted,auto_tile_rows
from .encode import encode_mp4,encode_replayable
from .timing import smoothstep

def make_movie(images, destination, width=1280, height=720, fps=30, seconds=3, transition=0.5, memory_bytes=128*1024**2, *, budgeted=False, cpu_limit=2, scratch_buffers=12, tile_rows=None, tile_workspace_bytes=8*1024**2, encoder_backend=None, retry_hardware=False, cpu_profile=None):
    """Optional budgeted mode estimates intermediate image buffers, not total RSS."""
    images=tuple(im.convert("RGBA") for im in images)
    if not images or seconds<=0 or not 0<=transition<seconds:
        raise ValueError("Invalid project")
    if tile_rows == "auto":
        tile_rows=auto_tile_rows(width,height,workspace_bytes=tile_workspace_bytes)
    def shot(i,t):
        p=max(0,min(1,t/seconds))
        return camera_view(images[i],width,height,1+0.12*smoothstep(p))
    def render(index,t):
        i=min(int(t/seconds),len(images)-1)
        local=t-i*seconds
        frame=shot(i,local)
        if transition and i+1<len(images) and local>seconds-transition:
            frame=crossfade(frame,shot(i+1,0),smoothstep((local-seconds+transition)/transition))
        return grade(vignette(frame) if tile_rows is None else vignette_tiled(frame,tile_rows=tile_rows)).tobytes()
    def frame_factory():
        if budgeted:
            return render_budgeted(render,len(images)*seconds,fps,width,height,memory_bytes,
                                   cpu_limit=cpu_limit,scratch_buffers=scratch_buffers)
        return render_frames(render,len(images)*seconds,fps,width,height,memory_bytes,cpu_limit=cpu_limit)
    encoding_options={} if cpu_profile is None else {"cpu_profile":cpu_profile}
    if retry_hardware:
        return encode_replayable(frame_factory,destination,width,height,fps,
                                 backend=encoder_backend or "auto",**encoding_options)
    if encoder_backend is not None:
        return encode_mp4(frame_factory(),destination,width,height,fps,backend=encoder_backend,**encoding_options)
    return encode_mp4(frame_factory(),destination,width,height,fps,**encoding_options)
