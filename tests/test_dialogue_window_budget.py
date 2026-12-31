import unittest
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene,Dialogue
from video_engine.storyboard import Shot
class DialogueWindowBudget(unittest.TestCase):
    def test_exact_limit_and_split(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("s",2),("A",),dialogue=(Dialogue("A","test",.25,1.75),))])
        jobs=scene_render_jobs(c,max_frames_per_job=12)
        total=sum(len(j["dialogue_windows"]) for j in jobs)
        self.assertEqual(total,4)
        self.assertEqual(scene_render_jobs(c,max_frames_per_job=12,max_dialogue_windows=total),jobs)
        with self.assertRaisesRegex(ValueError,"window limit exceeded"):scene_render_jobs(c,max_frames_per_job=12,max_dialogue_windows=total-1)
        with self.assertRaises(ValueError):scene_render_jobs(c,max_dialogue_windows=True)
