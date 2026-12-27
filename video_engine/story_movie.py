"""Render an explicitly compiled story route via a scene-renderer registry."""
from dataclasses import dataclass
from math import isfinite
from .story_continuity import CompiledStory
from .storyboard import shot_at
from .pipeline import render_frames
from .encode import encode_mp4
from PIL import Image

@dataclass(frozen=True)
class StoryMovieResult:
    frames: int
    shots: tuple[tuple[str,int],...]

def export_story_movie(story,renderers,destination,*,width,height,fps,
                       memory_bytes=128*1024**2):
    """Map each shot name to callable (local_time,width,height)->Pillow image.

    The author supplies scene renderers; no text-to-video model is implied.
    Short shots may receive zero frames at the requested FPS; counts report it.
    """
    if not isinstance(story,CompiledStory):raise TypeError("Expected CompiledStory")
    if not all(type(v) is int and v>0 and v%2==0 for v in (width,height)):
        raise ValueError("Expected positive even dimensions")
    if not isfinite(fps) or fps<=0:raise ValueError("Invalid FPS")
    mapping=dict(renderers)
    counts={s.name:0 for s in story.shots}
    if len(counts)!=len(story.shots) or not counts:raise ValueError("Invalid story shots")
    for name in counts:
        if not callable(mapping.get(name)):raise ValueError(f"Missing renderer: {name}")
    def render(i,t):
        shot,local=shot_at(story.shots,t)
        if shot is None:raise ValueError(f"Frame {i} outside story")
        im=mapping[shot.name](local,width,height)
        if not isinstance(im,Image.Image) or im.size!=(width,height):
            raise ValueError(f"Invalid frame for {shot.name}")
        counts[shot.name]+=1
        return im.convert("RGBA").tobytes()
    frames=render_frames(render,story.duration,fps,width,height,memory_bytes,cpu_limit=1)
    n=encode_mp4(frames,destination,width,height,fps)
    return StoryMovieResult(n,tuple(counts.items()))
