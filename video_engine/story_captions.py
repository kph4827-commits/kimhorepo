"""Route-accurate SRT captions from original, author-provided scene dialogue."""
from dataclasses import dataclass
from pathlib import Path
from .story_continuity import CompiledStory,dialogue_timing

@dataclass(frozen=True)
class Caption:
    start_ms: int
    end_ms: int
    text: str

def story_captions(story):
    """Allocate each shot's time proportionally to dialogue character counts.

    This is a deterministic reading-time estimate, not measured speech timing.
    All cues remain inside the compiled shot, with no overlap or zero length.
    """
    if not isinstance(story,CompiledStory):raise TypeError("Expected CompiledStory")
    dialogue=story.dialogue or ((),)*len(story.shots)
    if len(dialogue)!=len(story.shots):raise ValueError("Dialogue/shot mismatch")
    elapsed=0.;result=[]
    for shot,lines in zip(story.shots,dialogue):
        shot_start=elapsed
        start=round(elapsed*1000);elapsed+=shot.seconds;end=round(elapsed*1000)
        if not lines:continue
        if end-start<len(lines):raise ValueError("Shot too short for captions")
        texts=[" ".join(line.speaker.split())+": "+" ".join(line.text.split()) for line in lines]
        explicit=dialogue_timing(lines,shot.seconds)
        if explicit is not None:
            prev=start
            for (a,b),text in zip(explicit,texts):
                first=round((shot_start+a)*1000);last=round((shot_start+b)*1000)
                if not prev<=first<last<=end:raise ValueError("Dialogue interval too short at millisecond precision")
                result.append(Caption(first,last,text));prev=last
            continue
        weights=[max(1,len(t)) for t in texts];total=sum(weights)
        remaining=end-start-len(lines);used=0;prev=start
        for i,(text,weight) in enumerate(zip(texts,weights),1):
            used+=weight
            boundary=start+i+remaining*used//total
            result.append(Caption(prev,boundary,text));prev=boundary
    return tuple(result)

def _stamp(ms):
    hours,ms=divmod(ms,3600000);minutes,ms=divmod(ms,60000);seconds,ms=divmod(ms,1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"

def to_srt(story):
    return "\n\n".join(f"{i}\n{_stamp(c.start_ms)} --> {_stamp(c.end_ms)}\n{c.text}"
                       for i,c in enumerate(story_captions(story),1))+("\n" if any(story.dialogue) else "")

def export_srt(story,destination):
    """Write UTF-8 SRT; destination is explicitly supplied by the caller."""
    p=Path(destination)
    p.write_text(to_srt(story),encoding="utf-8")
    return len(story_captions(story))
