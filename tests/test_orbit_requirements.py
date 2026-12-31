import unittest,copy
from video_engine.story_scene_contract import build_frame_scene_contract,summarize_orbit_requirements
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
class OrbitRequirements(unittest.TestCase):
    def test_report_without_retiming(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("short",4/24,"orbit"),("A",)),Scene(Shot("wide",4/24),("A",)),Scene(Shot("long",8/24,"orbit"),("A",))])
        original=copy.deepcopy(c)
        r=summarize_orbit_requirements(c,-90,20,easing="smooth")
        self.assertFalse(r["passed"]);self.assertEqual(r["additional_frames"],4)
        self.assertEqual([s["additional_frames"] for s in r["orbit_scenes"]],[4,0]);self.assertEqual(c,original)
        self.assertTrue(summarize_orbit_requirements(c,90,45,easing="linear")["passed"])
    def test_invalid_gap(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("a",1),("A",))])
        c["scenes"][0]["start_frame"]=1
        with self.assertRaises(ValueError):summarize_orbit_requirements(c,90,20)
