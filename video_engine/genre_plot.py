"""Deterministic, editable five-beat plot templates and storyboard compilation."""
from dataclasses import dataclass
from math import isfinite
from .story_continuity import Scene,Dialogue,compile_story,CompiledStory
from .storyboard import Shot

# Each genre supplies a distinct beat progression. This is not a language model.
_BEATS={
 "action":(
     ("Mission","wide","The team sets out","I know what we need to accomplish."),
     ("Blockade","tracking","An obstacle blocks progress","We need another way."),
     ("Reversal","medium","The first approach fails","Let's change our plan."),
     ("Breakthrough","close","The team finds a new approach","Now we can try the alternative."),
     ("Aftermath","wide","The consequences become clear","We have learned from this.")),
 "mystery":(
     ("Question","wide","A puzzle emerges","Something does not add up."),
     ("Clue","close","A first clue is discovered","This might point somewhere."),
     ("Contradiction","medium","An assumption is challenged","That explanation cannot be right."),
     ("Deduction","close","The clues are connected","These details belong together."),
     ("Answer","wide","A plausible answer is revealed","Now we can explain the puzzle.")),
 "comedy":(
     ("Routine","wide","A simple plan begins","This should be straightforward."),
     ("Mixup","medium","A harmless mix-up occurs","That was not the plan."),
     ("Escalation","tracking","Attempts to fix it make it stranger","How did we end up here?"),
     ("Reframe","close","The team notices an absurd alternative","What if we stop trying so hard?"),
     ("Payoff","wide","The original situation returns with a twist","Well, that worked differently.")),
}
_WEIGHTS=(.15,.20,.25,.25,.15)

@dataclass(frozen=True)
class Plot:
    genre: str
    setting: str
    goal: str
    obstacle: str
    descriptions: tuple[str,...]
    scenes: tuple[Scene,...]
    compiled: CompiledStory


def generate_plot(genre,*,protagonist,ally,setting,goal,obstacle,duration=30.):
    """Build a structured scaffold using user-specified original story elements."""
    if genre not in _BEATS:
        raise ValueError("Unsupported genre")
    if not all(isinstance(x,str) and x.strip() for x in (protagonist,ally,setting,goal,obstacle)):
        raise ValueError("All story fields are required")
    if protagonist.strip()==ally.strip():
        raise ValueError("Characters must be distinct")
    if not isfinite(duration) or duration<=0:
        raise ValueError("Invalid duration")
    scenes=[]; descriptions=[]
    elapsed=0.
    states=("ready","introduced","blocked","reconsidered","resolved","closed")
    for i,(name,camera,structure,line) in enumerate(_BEATS[genre]):
        seconds=duration*_WEIGHTS[i] if i<4 else duration-elapsed
        elapsed+=seconds
        descriptions.append(f"{structure}. Setting: {setting}. Goal: {goal}. Obstacle: {obstacle}.")
        scenes.append(Scene(Shot(f"{i+1}_{name}",seconds,camera), (protagonist,ally),
            requires=(("plot_state",states[i]),),updates=(("plot_state",states[i+1]),),
            dialogue=(Dialogue(protagonist if i%2==0 else ally,line),)))
    compiled=compile_story([protagonist,ally],scenes,[("plot_state",states[0])])
    return Plot(genre,setting,goal,obstacle,tuple(descriptions),tuple(scenes),compiled)


def scene_schedule(plot):
    """Return (start_seconds, duration, scene, description) for renderer planning."""
    start=0.
    for scene,description in zip(plot.scenes,plot.descriptions):
        yield start,scene.shot.seconds,scene,description
        start+=scene.shot.seconds
