import unittest
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
class SceneJobBudget(unittest.TestCase):
    def test_budget_rejects_before_allocating_jobs(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("s",2),("A",))])
        self.assertEqual(len(scene_render_jobs(c,max_frames_per_job=8,max_jobs=6)),6)
        with self.assertRaisesRegex(ValueError,"count limit exceeded"):scene_render_jobs(c,max_frames_per_job=8,max_jobs=5)
        with self.assertRaises(ValueError):scene_render_jobs(c,max_jobs=True)
