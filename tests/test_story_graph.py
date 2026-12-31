import unittest
from video_engine.story_graph import StoryGraph,StoryNode
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot

def node(key,choices=(),requires=(),updates=(),emotions=()):
    return StoryNode(key,Scene(Shot(key,1),("Mira",),requires=requires,updates=updates),choices,emotions)

class StoryGraphTests(unittest.TestCase):
    def test_branches_emotions(self):
        g=StoryGraph([node("intro",(("investigate","a"),("leave","b")),updates=(("state","open"),)),
         node("a",requires=(("state","open"),),updates=(("state","solved"),),emotions=(("Mira",.8),)),
         node("b",requires=(("state","open"),),updates=(("state","closed"),),emotions=(("Mira",-.3),))],"intro")
        a=g.resolve(["Mira"],["investigate"]);b=g.resolve(["Mira"],["leave"])
        self.assertEqual(a.keys,("intro","a"));self.assertEqual(b.keys,("intro","b"))
        self.assertEqual(a.compiled.final_facts["state"],"solved")
        self.assertEqual(b.emotions[-1],(("Mira",-.3),))
        with self.assertRaises(ValueError):g.resolve(["Mira"])
        with self.assertRaises(ValueError):g.resolve(["Mira"],["leave","extra"])
    def test_cycle_unknown_and_unreachable(self):
        for nodes in ([node("a",(("next","a"),))],[node("a",(("next","b"),))],[node("a"),node("b")]):
            with self.subTest(nodes=nodes),self.assertRaises(ValueError):StoryGraph(nodes,"a")
    def test_route_continuity(self):
        g=StoryGraph([node("a",(("next","b"),)),node("b",requires=(("state","open"),))],"a")
        with self.assertRaisesRegex(ValueError,"Continuity mismatch"):g.resolve(["Mira"])
