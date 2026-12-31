import unittest
from video_engine.story_scene_contract import build_frame_scene_contract,recommend_scene_render_profile
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
class RenderProfileTests(unittest.TestCase):
    def setUp(self):
        self.c=build_frame_scene_contract(["A"],[Scene(Shot("orbit",5/24,"orbit"),("A",))])
    def test_full_hd_profile_and_sample_bound(self):
        p=recommend_scene_render_profile(self.c,min_frames_per_job=2,max_samples=8,max_job_raw_rgb_bytes=5*1920*1080*3,max_job_pixel_samples=5*1920*1080*2,max_total_pixel_samples=5*1920*1080*2)
        self.assertEqual((p["resolution"],p["samples"]),([1920,1080],2));self.assertEqual(p["pixel_samples"],20736000)
    def test_fallback_and_preserve_caller_order(self):
        p=recommend_scene_render_profile(self.c,max_samples=8,min_samples=2,max_job_raw_rgb_bytes=5*1280*720*3,max_job_pixel_samples=5*1280*720*2)
        self.assertEqual((p["resolution"],p["samples"]),([1280,720],2))
        self.assertEqual(recommend_scene_render_profile(self.c)["resolution"],[512,288])
        self.assertEqual(recommend_scene_render_profile(self.c,resolutions=[(96,96),(512,288)])["resolution"],[96,96])
    def test_invalid_candidates_and_impossible_budget(self):
        for candidates in ([(64,65)],[(1920,1082)],[]):
            with self.assertRaisesRegex(ValueError,"resolution candidate"):recommend_scene_render_profile(self.c,resolutions=candidates)
        with self.assertRaisesRegex(ValueError,"No render profile"):recommend_scene_render_profile(self.c,max_total_pixel_samples=1)
