import unittest
from video_engine.story_scene_contract import build_frame_scene_contract,summarize_scene_render_budget
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
class SceneSampleBudget(unittest.TestCase):
    def test_workload(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("orbit",8/24,"orbit"),("A",))])
        r=summarize_scene_render_budget(c,resolution=(64,64),samples=2,max_pixel_samples=65535)
        self.assertEqual(r["pixel_samples"],65536);self.assertFalse(r["passed"])
        self.assertTrue(summarize_scene_render_budget(c,resolution=(64,64),samples=2,max_pixel_samples=65536)["passed"])
