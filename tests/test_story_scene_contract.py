import json,unittest
from video_engine.story_continuity import Scene,Dialogue
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_scene_contract
class SceneContractTests(unittest.TestCase):
    def test_stable_ids_and_timing(self):
        scenes=[Scene(Shot("opening",2),("A",),updates=(("location","market"),)),
                Scene(Shot("next",3,camera="tracking"),("A","B"),requires=(("location","market"),),dialogue=(Dialogue("A","hello",.5,1),))]
        r=build_scene_contract(["A","B"],scenes)
        self.assertEqual(r["duration_seconds"],5)
        self.assertEqual(r["scenes"][1]["dialogue"][0]["start_seconds"],2.5)
        self.assertEqual(r["scenes"][0]["character_ids"][0],r["scenes"][1]["character_ids"][0])
        self.assertEqual(r,json.loads(json.dumps(r)))
        self.assertEqual(r,build_scene_contract(["A","B"],scenes))
    def test_unknown_timing_and_continuity(self):
        s=Scene(Shot("s",1),("A",),dialogue=(Dialogue("A","hi"),))
        self.assertIsNone(build_scene_contract(["A"],[s])["scenes"][0]["dialogue"][0]["start_seconds"])
        with self.assertRaises(ValueError):build_scene_contract(["A"],[Scene(Shot("s",1),("A",),requires=(("place","unknown"),))])
