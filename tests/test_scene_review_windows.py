import unittest
from video_engine.story_scene_contract import scene_review_windows
class SceneReviewTests(unittest.TestCase):
    def test_exact_windows_with_nondivisible_rate(self):
        jobs=[dict(start_frame=i*4,end_frame_exclusive=(i+1)*4,frames=4,fps=29,scene_id="a" if i<2 else "b") for i in range(3)]
        r=scene_review_windows(iter(jobs),sample_rate=44100)
        first,last=r["windows"]
        self.assertEqual((first["start_frame"],first["end_frame_exclusive"],last["start_frame"],last["end_frame_exclusive"]),(0,8,8,12))
        self.assertEqual(first["end_sample_exclusive"],last["start_sample"])
        self.assertEqual(last["end_sample_exclusive"],r["total_samples"])
