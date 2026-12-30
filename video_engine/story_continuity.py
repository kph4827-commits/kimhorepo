"""Explicit continuity tracking and compilation to the existing storyboard."""
from dataclasses import dataclass
from types import MappingProxyType
from math import isfinite
from .storyboard import Shot


@dataclass(frozen=True)
class Dialogue:
    speaker: str
    text: str
    start_seconds: float | None = None
    end_seconds: float | None = None


@dataclass(frozen=True)
class Scene:
    shot: Shot
    cast: tuple[str,...]
    requires: tuple[tuple[str,str],...] = ()
    updates: tuple[tuple[str,str],...] = ()
    dialogue: tuple[Dialogue,...] = ()
    clears: tuple[str,...] = ()


@dataclass(frozen=True)
class CompiledStory:
    shots: tuple[Shot,...]
    duration: float
    final_facts: object
    dialogue: tuple[tuple[Dialogue,...],...] = ()


def _pairs(items, label):
    result={}
    for key,value in items:
        if not isinstance(key,str) or not key.strip() or not isinstance(value,str) or not value.strip():
            raise ValueError(f"Invalid {label} fact")
        if key in result:
            raise ValueError(f"Duplicate {label} fact: {key}")
        result[key]=value
    return result


def dialogue_timing(lines,duration):
    """Return explicit shot-local intervals or None for estimated dialogue.

    A shot must use one mode consistently. Intervals are authored, not inferred
    from speech; intentional silence between lines is preserved.
    """
    lines=tuple(lines)
    if not any(line.start_seconds is not None or line.end_seconds is not None for line in lines):
        return None
    previous=0.;result=[]
    for line in lines:
        a,b=line.start_seconds,line.end_seconds
        if any(type(v) not in (int,float) or not isfinite(v) for v in (a,b)):
            raise ValueError("Mixed or invalid explicit dialogue timing")
        if not previous<=a<b<=duration:
            raise ValueError("Dialogue timing overlaps or exceeds shot")
        previous=b;result.append((a,b))
    return tuple(result)


def compile_story(characters, scenes, initial_facts=()):
    """Validate continuity and compile the authored story."""
    return _compile_story(characters,scenes,initial_facts)[0]


def _compile_story(characters, scenes, initial_facts=(), *, collect_timing=False):
    """Reject unknown cast, repeated scenes, invalid speakers and missing facts.

    Facts are explicit author-supplied strings, not inferred from dialogue.
    Updates and explicit clears apply after each scene; cleared facts cannot
    satisfy later requirements.
    """
    characters=tuple(characters)
    if not characters or any(not isinstance(c,str) or not c.strip() for c in characters):
        raise ValueError("Invalid characters")
    if len(set(characters))!=len(characters):
        raise ValueError("Duplicate characters")
    allowed=set(characters)
    facts=_pairs(initial_facts,"initial")
    seen=set()
    shots=[]
    dialogues=[];timings=[]
    for scene in scenes:
        shot=scene.shot
        if shot.name in seen:
            raise ValueError(f"Duplicate scene: {shot.name}")
        cast=set(scene.cast)
        if not cast<=allowed or len(cast)!=len(scene.cast):
            raise ValueError(f"Unknown or duplicate cast: {shot.name}")
        for line in scene.dialogue:
            if line.speaker not in cast or not isinstance(line.text,str) or not line.text.strip():
                raise ValueError(f"Invalid dialogue: {shot.name}")
        intervals=dialogue_timing(scene.dialogue,shot.seconds)
        if collect_timing:timings.append(intervals)
        for key,value in _pairs(scene.requires,"required").items():
            if facts.get(key)!=value:
                raise ValueError(f"Continuity mismatch in {shot.name}: {key}")
        updates=_pairs(scene.updates,"updated")
        clears=scene.clears
        if not isinstance(clears,tuple) or any(not isinstance(k,str) or not k.strip() for k in clears) or len(set(clears))!=len(clears):
            raise ValueError(f"Invalid cleared facts: {shot.name}")
        if any(k not in facts or k in updates for k in clears):
            raise ValueError(f"Missing or conflicting cleared fact: {shot.name}")
        for key in clears:del facts[key]
        facts.update(updates)
        seen.add(shot.name)
        shots.append(shot)
        dialogues.append(tuple(scene.dialogue))
    if not shots:
        raise ValueError("Story requires at least one scene")
    return CompiledStory(tuple(shots),sum(s.seconds for s in shots),MappingProxyType(facts),tuple(dialogues)),timings
