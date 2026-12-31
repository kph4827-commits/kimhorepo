"""Explicit continuity tracking and compilation to the existing storyboard."""
from dataclasses import dataclass
from types import MappingProxyType
from math import isfinite
from itertools import islice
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


# Contract v1 budgets: long works should be compiled in bounded chapters.
_MAX_CHARACTERS = 128
_MAX_SCENES = 512
_MAX_FACTS = 4096
_MAX_FACT_DELTAS = 32768
_MAX_DIALOGUE_PER_SCENE = 128
_MAX_DIALOGUE_TOTAL = 8192
_MAX_TEXT_CHARS = 2 * 1024 * 1024


def _bounded_tuple(items, limit, label):
    """Bound even generator input before allocating or hashing its contents."""
    if isinstance(items, (str, bytes, dict)):
        raise ValueError(f"Invalid {label} collection")
    if type(items) is tuple:
        result = items
    else:
        try:
            result = tuple(islice(items, limit + 1))
        except TypeError as exc:
            raise ValueError(f"Invalid {label} collection") from exc
    if len(result) > limit:
        raise ValueError(f"{label} budget exceeded")
    return result


def _finite_number(value):
    if type(value) not in (int, float):
        return False
    try:
        return isfinite(value)
    except OverflowError:
        return False


def _valid_text(value, limit):
    if type(value) is not str or not 1 <= len(value) <= limit or not value.strip() or "\0" in value:
        return False
    try:
        value.encode("utf-8")
    except UnicodeError:
        return False
    return True


def _pairs(items, label):
    result={}
    for item in _bounded_tuple(items, _MAX_FACTS, label + " fact"):
        if not isinstance(item, (tuple, list)) or len(item) != 2:
            raise ValueError(f"Invalid {label} fact pair")
        key, value = item
        if not _valid_text(key, 256) or not _valid_text(value, 4096):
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
    lines = _bounded_tuple(lines, _MAX_DIALOGUE_PER_SCENE, "Dialogue")
    if not lines:
        return None
    if not isinstance(lines[0], Dialogue):
        raise ValueError("Invalid dialogue")
    timed = lines[0].start_seconds is not None or lines[0].end_seconds is not None
    previous=0.;result=[]
    for line in lines:
        if not isinstance(line, Dialogue):
            raise ValueError("Invalid dialogue")
        a,b=line.start_seconds,line.end_seconds
        if not timed:
            if a is not None or b is not None:
                raise ValueError("Mixed or invalid explicit dialogue timing")
            continue
        if any(not _finite_number(v) for v in (a,b)):
            raise ValueError("Mixed or invalid explicit dialogue timing")
        if not previous<=a<b<=duration:
            raise ValueError("Dialogue timing overlaps or exceeds shot")
        previous=b;result.append((a,b))
    return tuple(result) if timed else None


def compile_story(characters, scenes, initial_facts=()):
    """Validate continuity and compile the authored story."""
    return _compile_story(characters,scenes,initial_facts)[0]


def _compile_story(characters, scenes, initial_facts=(), *, collect_timing=False):
    """Reject unknown cast, repeated scenes, invalid speakers and missing facts.

    Facts are explicit author-supplied strings, not inferred from dialogue.
    Updates and explicit clears apply after each scene; cleared facts cannot
    satisfy later requirements.
    """
    characters = _bounded_tuple(characters, _MAX_CHARACTERS, "Character")
    scenes = _bounded_tuple(scenes, _MAX_SCENES, "Scene")
    if not characters or any(not _valid_text(c, 256) for c in characters):
        raise ValueError("Invalid characters")
    allowed = set(characters)
    if len(allowed) != len(characters):
        raise ValueError("Duplicate characters")
    facts = _pairs(initial_facts, "initial")
    text_chars = sum(map(len, characters)) + sum(len(k) + len(v) for k, v in facts.items())
    delta_count = dialogue_count = 0
    def charge_text(count):
        nonlocal text_chars
        text_chars += count
        if text_chars > _MAX_TEXT_CHARS:
            raise ValueError("Story text budget exceeded")
    charge_text(0)
    seen=set()
    shots=[]
    dialogues=[];timings=[]
    duration = 0
    for scene in scenes:
        if not isinstance(scene, Scene) or not isinstance(scene.shot, Shot):
            raise ValueError("Invalid scene or shot")
        shot=scene.shot
        if not _valid_text(shot.name, 256) or not _finite_number(shot.seconds):
            raise ValueError("Invalid shot name or duration")
        end = duration + shot.seconds
        if not _finite_number(end) or end <= duration:
            raise ValueError("Invalid cumulative story duration")
        duration = end
        charge_text(len(shot.name))
        if shot.name in seen:
            raise ValueError(f"Duplicate scene: {shot.name}")
        # Scene fields must be replayable; the exporter reads them again after
        # validation. One-shot iterators here could otherwise bypass validation.
        if any(not isinstance(v, (list, tuple)) for v in (scene.cast, scene.dialogue, scene.requires, scene.updates)):
            raise ValueError("Invalid scene collection")
        cast_rows = _bounded_tuple(scene.cast, _MAX_CHARACTERS, "Cast")
        if any(not _valid_text(c, 256) for c in cast_rows):
            raise ValueError("Invalid cast")
        cast=set(cast_rows)
        if not cast<=allowed or len(cast)!=len(cast_rows):
            raise ValueError(f"Unknown or duplicate cast: {shot.name}")
        charge_text(sum(map(len, cast_rows)))
        lines = _bounded_tuple(scene.dialogue, _MAX_DIALOGUE_PER_SCENE, "Dialogue")
        dialogue_count += len(lines)
        if dialogue_count > _MAX_DIALOGUE_TOTAL:
            raise ValueError("Story dialogue budget exceeded")
        for line in lines:
            if (not isinstance(line, Dialogue) or not _valid_text(line.speaker, 256)
                    or line.speaker not in cast or not _valid_text(line.text, 8192)):
                raise ValueError(f"Invalid dialogue: {shot.name}")
            charge_text(len(line.speaker) + len(line.text))
        intervals=dialogue_timing(lines,shot.seconds)
        if collect_timing:timings.append(intervals)
        required = _pairs(scene.requires,"required")
        updates = _pairs(scene.updates,"updated")
        clears=scene.clears
        if (not isinstance(clears,tuple) or len(clears) > _MAX_FACTS
                or any(not _valid_text(k, 256) for k in clears) or len(set(clears))!=len(clears)):
            raise ValueError(f"Invalid cleared facts: {shot.name}")
        delta_count += len(required) + len(updates) + len(clears)
        if delta_count > _MAX_FACT_DELTAS:
            raise ValueError("Story fact delta budget exceeded")
        charge_text(sum(len(k) + len(v) for rows in (required, updates) for k, v in rows.items()) + sum(map(len, clears)))
        for key,value in required.items():
            if facts.get(key)!=value:
                raise ValueError(f"Continuity mismatch in {shot.name}: {key}")
        if any(k not in facts or k in updates for k in clears):
            raise ValueError(f"Missing or conflicting cleared fact: {shot.name}")
        for key in clears:del facts[key]
        facts.update(updates)
        if len(facts) > _MAX_FACTS:
            raise ValueError("Story fact state budget exceeded")
        seen.add(shot.name)
        shots.append(shot)
        dialogues.append(lines)
    if not shots:
        raise ValueError("Story requires at least one scene")
    return CompiledStory(tuple(shots),duration,MappingProxyType(facts),tuple(dialogues)),timings
