import unittest
from video_engine.story_scene_contract import build_frame_scene_contract,recommend_scene_render_samples,summarize_scene_render_budget
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
class SampleRecommendationTests(unittest.TestCase):
    def test_combined_total_and_peak_budget(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("orbit",7/24,"orbit"),("A",))])
        opts=dict(resolution=(64,64),max_frames_per_job=4,min_frames_per_job=2,max_total_pixel_samples=7*4096*4,max_job_pixel_samples=4*4096*3)
        n=recommend_scene_render_samples(c,**opts)
        self.assertEqual(n,3)
        r=summarize_scene_render_budget(c,resolution=(64,64),max_frames_per_job=4,min_frames_per_job=2,samples=n,max_pixel_samples=opts["max_total_pixel_samples"],max_job_pixel_samples=opts["max_job_pixel_samples"])
        self.assertTrue(r["passed"])
        self.assertEqual(recommend_scene_render_samples(c,max_samples=8),8)
    def test_rejects_budget_below_minimum(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("orbit",7/24,"orbit"),("A",))])
        with self.assertRaisesRegex(ValueError,"minimum samples"):
            recommend_scene_render_samples(c,resolution=(64,64),min_samples=2,max_total_pixel_samples=7*4096*2-1)
        for v in (True,1.5,0):
            with self.assertRaisesRegex(ValueError,"sample budget"):recommend_scene_render_samples(c,max_job_pixel_samples=v)
