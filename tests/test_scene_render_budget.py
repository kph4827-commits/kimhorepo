import unittest
from unittest.mock import patch
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,summarize_scene_render_budget
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
class SceneRenderBudget(unittest.TestCase):
    def test_summary_no_jobs(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("one",.5),("A",)),Scene(Shot("two",.25),("A",))])
        jobs=scene_render_jobs(c,max_frames_per_job=4,min_frames_per_job=2)
        with patch("video_engine.story_scene_contract._id",side_effect=AssertionError("unneeded job")):
            r=summarize_scene_render_budget(c,max_frames_per_job=4,min_frames_per_job=2,resolution=(64,64),max_jobs=4)
        self.assertEqual(r["jobs"],len(jobs));self.assertEqual(r["raw_rgb_bytes"],18*64*64*3);self.assertFalse(r["passed"])
        self.assertTrue(summarize_scene_render_budget(c,max_frames_per_job=4,min_frames_per_job=2,max_jobs=5)["passed"])
