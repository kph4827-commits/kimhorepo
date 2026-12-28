"""Render an explicitly compiled story route via a scene-renderer registry."""
from dataclasses import dataclass
from math import isfinite
from .story_continuity import CompiledStory
from .storyboard import shot_at
from .caption_overlay import CaptionOverlay
from .pipeline import render_frames
from .encode import encode_mp4
from PIL import Image
from pathlib import Path
from tempfile import TemporaryDirectory
from .story_voice import write_dialogue_track,VoiceTrackResult
from .audio import mux_audio

@dataclass(frozen=True)
class StoryMovieResult:
    frames: int
    shots: tuple[tuple[str,int],...]
    voice_track: VoiceTrackResult | None = None
    playback_duration_seconds: float | None = None

def export_story_movie(story,renderers,destination,*,width,height,fps,
                       memory_bytes=128*1024**2,transition_seconds=0.,
                       caption_font=None,caption_font_size=24,caption_font_index=0,
                       dialogue_audio=None,audio_sample_rate=16000,dialogue_resample=False,dialogue_target_rms_dbfs=None,dialogue_fade_ms=0.,dialogue_release_ms=None,dialogue_cue_fades=None,dialogue_cue_gain_caps_db=None,dialogue_cue_target_rms_dbfs=None,dialogue_measure_output_levels=False):
    """Map each shot name to callable (local_time,width,height)->Pillow image.

    The author supplies scene renderers; no text-to-video model is implied.
    Short shots may receive zero frames at the requested FPS; counts report it.
    Optional incoming fade/wipe uses the prior shot's final still, not overlap duration.
    An explicitly supplied font enables timed caption burn-in after transitions.
    Optional local WAVs are cue-indexed and muxed with the rendered video.
    """
    if not isinstance(story,CompiledStory):raise TypeError("Expected CompiledStory")
    if not all(type(v) is int and v>0 and v%2==0 for v in (width,height)):
        raise ValueError("Expected positive even dimensions")
    if not isfinite(fps) or fps<=0:raise ValueError("Invalid FPS")
    if not isfinite(transition_seconds) or transition_seconds<0:raise ValueError("Invalid transition duration")
    captions=None if caption_font is None else CaptionOverlay(story,width,height,caption_font,
                                                              font_size=caption_font_size,font_index=caption_font_index)
    mapping=dict(renderers)
    counts={s.name:0 for s in story.shots}
    if len(counts)!=len(story.shots) or not counts:raise ValueError("Invalid story shots")
    for name in counts:
        if not callable(mapping.get(name)):raise ValueError(f"Missing renderer: {name}")
    previous={s.name:story.shots[i-1] for i,s in enumerate(story.shots) if i>0}
    last_stills={}
    def draw(shot,local):
        im=mapping[shot.name](local,width,height)
        if not isinstance(im,Image.Image) or im.size!=(width,height):
            raise ValueError(f"Invalid frame for {shot.name}")
        return im.convert("RGBA")
    def render(i,t):
        shot,local=shot_at(story.shots,t)
        if shot is None:raise ValueError(f"Frame {i} outside story")
        im=draw(shot,local)
        duration=min(transition_seconds,shot.seconds)
        prev=previous.get(shot.name)
        if duration>0 and prev is not None and shot.transition in ("fade","wipe") and local<duration:
            # Only keep the preceding still for the active transition.
            if prev.name not in last_stills:
                from math import nextafter
                last_stills.clear()
                last_stills[prev.name]=draw(prev,nextafter(prev.seconds,0.))
            old=last_stills[prev.name]
            alpha=max(0.,min(1.,local/duration))
            if shot.transition=="fade":im=Image.blend(old,im,alpha)
            else:
                edge=round(width*alpha)
                composite=old.copy()
                if edge:composite.paste(im.crop((0,0,edge,height)),(0,0))
                im=composite
        else:last_stills.clear()
        if captions is not None:im=captions.apply(im,t)
        counts[shot.name]+=1
        return im.tobytes()
    frames=render_frames(render,story.duration,fps,width,height,memory_bytes,cpu_limit=1)
    voice_result=None
    if dialogue_audio is None:
        n=encode_mp4(frames,destination,width,height,fps)
    else:
        dialogue_audio=dict(dialogue_audio)
        if any(Path(src).resolve()==Path(destination).resolve() for src in dialogue_audio.values()):
            raise ValueError("Voice source equals movie destination")
        with TemporaryDirectory(dir=Path(destination).resolve().parent) as d:
            audio=Path(d)/"dialogue.wav";video=Path(d)/"video.mp4"
            voice_result=write_dialogue_track(story,dialogue_audio,audio,sample_rate=audio_sample_rate,resample=dialogue_resample,target_rms_dbfs=dialogue_target_rms_dbfs,voice_fade_ms=dialogue_fade_ms,voice_release_ms=dialogue_release_ms,cue_fades=dialogue_cue_fades,cue_gain_caps_db=dialogue_cue_gain_caps_db,cue_target_rms_dbfs=dialogue_cue_target_rms_dbfs,measure_output_levels=dialogue_measure_output_levels)
            n=encode_mp4(frames,video,width,height,fps)
            mux_audio(video,audio,destination,duration_seconds=n/fps)
    return StoryMovieResult(n,tuple(counts.items()),voice_result,n/fps)
