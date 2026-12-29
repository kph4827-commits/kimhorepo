import unittest
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
class TotalSceneBudget(unittest.TestCase):
    def test_hd_total_and_per_job_limits(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("orbit",7/24,"orbit"),("A",))])
        opts=dict(resolution=(1920,1080),samples=1,min_frames_per_job=2,max_job_pixel_samples=8294400,max_total_raw_rgb_bytes=43545600,max_total_pixel_samples=14515200,continuous_orbit=True)
        jobs=scene_render_jobs(c,**opts)
        self.assertEqual([j["frames"] for j in jobs],[4,3])
        self.assertEqual([j["orbit_frame_offset"] for j in jobs],[0,4])
        for key,label in (("max_total_raw_rgb_bytes","Total raw RGB"),("max_total_pixel_samples","Total pixel sample")):
            with self.assertRaisesRegex(ValueError,label):
                scene_render_jobs(c,**{**opts,key:opts[key]-1})
    def test_invalid_budget_checked_before_scene_access(self):
        c=dict(schema_version=1,fps=24,frame_count=8,scenes=None)
        for input_limit in (True,0,1.5):
            with self.assertRaisesRegex(ValueError,"Invalid total pixel sample budget"):
                scene_render_jobs(c,max_total_pixel_samples=input_limit)
        with self.assertRaisesRegex(ValueError,"Total pixel sample budget exceeded"):
            scene_render_jobs(c,max_total_pixel_samples=1)
