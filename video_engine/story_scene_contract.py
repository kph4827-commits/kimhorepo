"""Versioned JSON-ready storyboard contract for downstream 3D consumers."""
from hashlib import sha256
from .story_continuity import compile_story,dialogue_timing

def _id(kind,text):
    return kind+"_"+sha256(text.encode("utf-8")).hexdigest()[:24]

def build_scene_contract(characters,scenes,initial_facts=()):
    """Validate continuity using existing engine; emit stable IDs and absolute shot times.
    Unknown dialogue intervals remain null rather than guessing.
    No geometry, motion, voice or renderer is generated here.
    """
    characters=tuple(characters);scenes=tuple(scenes)
    if len(characters)>128 or len(scenes)>512:raise ValueError("Scene contract exceeds bounds")
    story=compile_story(characters,scenes,initial_facts)
    cast_map={c:_id("character",c) for c in characters}
    timeline=[];start=0.
    for scene in scenes:
        shot=scene.shot;intervals=dialogue_timing(scene.dialogue,shot.seconds)
        sid=_id("scene",shot.name);dialogue=[]
        for i,line in enumerate(scene.dialogue):
            bounds=intervals[i] if intervals is not None else None
            dialogue.append({"id":_id("cue",sid+":"+str(i)),"character_id":cast_map[line.speaker],
                             "text":line.text,"start_seconds":start+bounds[0] if bounds else None,
                             "end_seconds":start+bounds[1] if bounds else None})
        end=start+shot.seconds
        timeline.append({"id":sid,"name":shot.name,"start_seconds":start,"end_seconds":end,
                         "camera":shot.camera,"transition":shot.transition,
                         "character_ids":[cast_map[c] for c in scene.cast],
                         "requires":dict(scene.requires),"updates":dict(scene.updates),"dialogue":dialogue})
        start=end
    return {"schema_version":1,"type":"kimho_scene_contract","duration_seconds":story.duration,
            "characters":[{"id":cast_map[c],"name":c} for c in characters],
            "scenes":timeline,"final_facts":dict(story.final_facts)}

def build_frame_scene_contract(characters,scenes,initial_facts=(),*,fps=24):
    """Convert absolute scene boundaries to half-open integer frame ranges.

    Rounding cumulative boundaries (rather than each duration) avoids drift.
    A shot shorter than the frame grid is rejected, not silently dropped.
    Dialogue intervals remain null if unknown; a known sub-frame cue may
    have zero frame duration but its exact seconds are retained.
    """
    from math import floor
    if type(fps) is not int or not 1<=fps<=120:raise ValueError("Invalid frame rate")
    result=build_scene_contract(characters,scenes,initial_facts)
    def frame(t):return floor(t*fps+.5)
    for scene in result["scenes"]:
        first,last=frame(scene["start_seconds"]),frame(scene["end_seconds"])
        if last<=first:raise ValueError("Scene has no frames at requested rate")
        scene.update(start_frame=first,end_frame_exclusive=last)
        for cue in scene["dialogue"]:
            a,b=cue["start_seconds"],cue["end_seconds"]
            cue.update(start_frame=frame(a) if a is not None else None,
                       end_frame_exclusive=frame(b) if b is not None else None)
    result.update(fps=fps,frame_count=frame(result["duration_seconds"]))
    return result
