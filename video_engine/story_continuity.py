"""Explicit continuity tracking and compilation to the existing storyboard."""
from dataclasses import dataclass
from types import MappingProxyType
from .storyboard import Shot


@dataclass(frozen=True)
class Dialogue:
    speaker: str
    text: str


@dataclass(frozen=True)
class Scene:
    shot: Shot
    cast: tuple[str,...]
    requires: tuple[tuple[str,str],...] = ()
    updates: tuple[tuple[str,str],...] = ()
    dialogue: tuple[Dialogue,...] = ()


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


def compile_story(characters, scenes, initial_facts=()):
    """Reject unknown cast, repeated scenes, invalid speakers and missing facts.

    Facts are explicit author-supplied strings, not inferred from dialogue.
    Updates apply after each scene and may intentionally change a prior fact.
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
    dialogues=[]
    for scene in scenes:
        shot=scene.shot
        if shot.name in seen:
            raise ValueError(f"Duplicate scene: {shot.name}")
        if not set(scene.cast)<=allowed or len(set(scene.cast))!=len(scene.cast):
            raise ValueError(f"Unknown or duplicate cast: {shot.name}")
        for line in scene.dialogue:
            if line.speaker not in scene.cast or not isinstance(line.text,str) or not line.text.strip():
                raise ValueError(f"Invalid dialogue: {shot.name}")
        for key,value in _pairs(scene.requires,"required").items():
            if facts.get(key)!=value:
                raise ValueError(f"Continuity mismatch in {shot.name}: {key}")
        facts.update(_pairs(scene.updates,"updated"))
        seen.add(shot.name)
        shots.append(shot)
        dialogues.append(tuple(scene.dialogue))
    if not shots:
        raise ValueError("Story requires at least one scene")
    return CompiledStory(tuple(shots),sum(s.seconds for s in shots),MappingProxyType(facts),tuple(dialogues))
