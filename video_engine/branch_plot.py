"""Compile deterministic genre templates into editable two-ending story graphs."""
from dataclasses import dataclass
from .genre_plot import generate_plot
from .story_graph import StoryGraph,StoryNode
from .story_continuity import Scene,Dialogue
from .storyboard import Shot

@dataclass(frozen=True)
class BranchPlot:
    graph: StoryGraph
    characters: tuple[str,...]
    initial_facts: tuple[tuple[str,str],...]
    outcomes: tuple[str,...]

def generate_branch_plot(genre,*,protagonist,ally,setting,goal,obstacle,
                         alternative_outcome,duration=30.):
    """The author supplies the alternate ending; no natural-language inference."""
    if not isinstance(alternative_outcome,str) or not alternative_outcome.strip():
        raise ValueError("Alternative outcome required")
    p=generate_plot(genre,protagonist=protagonist,ally=ally,setting=setting,
                    goal=goal,obstacle=obstacle,duration=duration)
    s=p.scenes
    nodes=[StoryNode("intro",s[0],(("continue","obstacle"),)),
           StoryNode("obstacle",s[1],(("continue","decision"),)),
           StoryNode("decision",s[2],(("pursue","resolve"),("reframe","alternative")),
                     ((protagonist,-.4),)),
           StoryNode("resolve",s[3],(("finish","ending"),),((protagonist,.5),)),
           StoryNode("ending",s[4],(),((protagonist,.8),))]
    alt=Scene(Shot("alternative_resolution",s[3].shot.seconds,"medium"),
        (protagonist,ally),requires=(("plot_state","reconsidered"),),
        updates=(("plot_state","resolved"),("ending","alternative")),
        dialogue=(Dialogue(ally,alternative_outcome),))
    ending=Scene(Shot("alternative_ending",s[4].shot.seconds,"wide"),(protagonist,ally),
        requires=(("plot_state","resolved"),("ending","alternative")),
        updates=(("plot_state","closed"),),dialogue=(Dialogue(protagonist,"We chose a different path."),))
    nodes.extend([StoryNode("alternative",alt,(("finish","alt_end"),),((ally,.3),)),
                  StoryNode("alt_end",ending,(),((protagonist,.4),))])
    graph=StoryGraph(nodes,"intro")
    characters=(protagonist,ally);facts=(("plot_state","ready"),)
    graph.validate_all_routes(characters,facts,max_routes=2)
    return BranchPlot(graph,characters,facts,(goal,alternative_outcome))
