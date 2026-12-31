import unittest
from video_engine.branch_plot import generate_branch_plot
from video_engine.story_graph import StoryGraph,StoryNode
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot

class BranchPlotTests(unittest.TestCase):
    def args(self):
        return dict(protagonist="Mira",ally="Ren",setting="island",goal="find a compass",
               obstacle="broken map",alternative_outcome="Ask the harbor keeper for help.",duration=22)
    def test_all_genres_both_routes(self):
        for g in ("action","mystery","comedy"):
            p=generate_branch_plot(g,**self.args())
            routes=p.graph.validate_all_routes(p.characters,p.initial_facts)
            self.assertEqual(len(routes),2)
            self.assertTrue(all(r.compiled.final_facts["plot_state"]=="closed" for r in routes))
            self.assertTrue(all(abs(r.compiled.duration-22)<1e-8 for r in routes))
            self.assertEqual(routes[1].compiled.final_facts["ending"],"alternative")
    def test_limit(self):
        p=generate_branch_plot("action",**self.args())
        with self.assertRaisesRegex(ValueError,"route limit"):
            p.graph.validate_all_routes(p.characters,p.initial_facts,max_routes=1)
    def test_invalid_alternate_path_detected(self):
        a=StoryNode("a",Scene(Shot("a",1),("Mira",)),(("good","b"),("bad","c")))
        b=StoryNode("b",Scene(Shot("b",1),("Mira",)))
        c=StoryNode("c",Scene(Shot("c",1),("Mira",),requires=(("x","missing"),)))
        with self.assertRaisesRegex(ValueError,"Continuity mismatch"):
            StoryGraph([a,b,c],"a").validate_all_routes(["Mira"])
