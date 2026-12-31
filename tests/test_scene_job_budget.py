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

    def test_late_scene_rejected_before_any_job_id(self):
        from unittest.mock import patch
        c=build_frame_scene_contract(["A"],[Scene(Shot("first",.25),("A",)),Scene(Shot("second",.25),("A",))])
        self.assertEqual(len(scene_render_jobs(c,max_frames_per_job=3,max_jobs=4)),4)
        with patch("video_engine.story_scene_contract._id",side_effect=AssertionError("job allocated prematurely")):
            with self.assertRaisesRegex(ValueError,"count limit exceeded"):scene_render_jobs(c,max_frames_per_job=3,max_jobs=3)
            c["scenes"][1]["start_frame"]+=1
            with self.assertRaisesRegex(ValueError,"Noncontiguous"):scene_render_jobs(c,max_frames_per_job=3)
