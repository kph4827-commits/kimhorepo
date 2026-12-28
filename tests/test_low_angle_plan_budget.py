import unittest
from video_engine.storyboard import Shot
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan,unpack_scene_render_plan
class LowAnglePlanBudget(unittest.TestCase):
    def test_camera_and_budget(self):
        contract=build_frame_scene_contract(["A"],[Scene(Shot("s",2,camera="low_angle"),("A",))])
        jobs=scene_render_jobs(contract,max_frames_per_job=16)
        self.assertEqual(len(jobs),3)
        for indexed in (False,True):
            packed=pack_scene_render_plan(jobs,indexed=indexed)
            expanded=unpack_scene_render_plan(packed,max_jobs=3)
            self.assertEqual(expanded,jobs)
            self.assertEqual(expanded[0]["camera"],"low_angle")
            expanded[0]["character_ids"].append("extra")
            self.assertEqual(unpack_scene_render_plan(packed),jobs)
            with self.assertRaises(ValueError):unpack_scene_render_plan(packed,max_jobs=2)
