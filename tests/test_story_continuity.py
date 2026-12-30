import unittest
from video_engine.storyboard import Shot, shot_at
from video_engine.story_continuity import Scene, Dialogue, compile_story

class StoryContinuityTests(unittest.TestCase):
    def test_compile_and_timeline(self):
        scenes=[
            Scene(Shot("arrival",2),("Mira",),requires=(("gate","shut"),),
                  updates=(("gate","open"),),dialogue=(Dialogue("Mira","We are here."),)),
            Scene(Shot("departure",3,"tracking"),("Mira","Ren"),requires=(("gate","open"),))]
        r=compile_story(["Mira","Ren"],scenes,[("gate","shut")])
        self.assertEqual(r.duration,5)
        self.assertEqual(r.final_facts["gate"],"open")
        self.assertEqual(shot_at(r.shots,2.5),(scenes[1].shot,.5))
    def test_invalid_cast_dialogue_and_duplicates(self):
        for scenes in [
            [Scene(Shot("a",1),("Unknown",))],
            [Scene(Shot("a",1),("Mira",),dialogue=(Dialogue("Ren","Hi"),))],
            [Scene(Shot("a",1),()),Scene(Shot("a",1),())],
            [Scene(Shot("a",1),(),updates=(("x","a"),("x","b")))],
        ]:
            with self.subTest(scenes=scenes),self.assertRaises(ValueError):
                compile_story(["Mira","Ren"],scenes)
    def test_missing_fact(self):
        with self.assertRaisesRegex(ValueError,"Continuity mismatch"):
            compile_story(["Mira"],[Scene(Shot("a",1),(),requires=(("gate","open"),))])

    def test_explicit_fact_clear_and_reintroduce(self):
        scene=Scene(Shot("handoff",1),("Mira",),requires=(("key","held"),),clears=("key",))
        r=compile_story(["Mira"],[scene],(("key","held"),))
        self.assertNotIn("key",r.final_facts)
        with self.assertRaisesRegex(ValueError,"Continuity mismatch"):
            compile_story(["Mira"],[scene,Scene(Shot("later",1),(),requires=(("key","held"),))],(("key","held"),))
        r=compile_story(["Mira"],[scene,Scene(Shot("find",1),(),updates=(("key","found"),))],(("key","held"),))
        self.assertEqual(r.final_facts["key"],"found")

    def test_invalid_fact_clear(self):
        for clears,updates in [(("missing",),()),(("key","key"),()),(("key",),(("key","new"),)),((" ",),())]:
            with self.subTest(clears=clears,updates=updates), self.assertRaises(ValueError):
                compile_story(["Mira"],[Scene(Shot("a",1),(),clears=clears,updates=updates)],(("key","held"),))
