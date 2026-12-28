import unittest
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
class JobMinimumTests(unittest.TestCase):
    def test_avoid_single_frame_tail(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("one",25/24),("A",))])
        r=scene_render_jobs(c,max_frames_per_job=24,min_frames_per_job=2)
        self.assertEqual([j["frames"] for j in r],[23,2])
        self.assertEqual([j["scene_start_frame"] for j in r],[0,23])
        with self.assertRaises(ValueError):scene_render_jobs(c,max_frames_per_job=24,min_frames_per_job=15)
