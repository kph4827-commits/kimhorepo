import unittest
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
class AutoSceneBudgetTests(unittest.TestCase):
    def test_direct_budget_split_matches_manual_and_orbit(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("orbit",9/24,"orbit"),("A",))])
        opts=dict(min_frames_per_job=2,continuous_orbit=True)
        jobs=scene_render_jobs(c,resolution=(64,64),samples=2,max_job_pixel_samples=32768,max_job_raw_rgb_bytes=49152,**opts)
        self.assertEqual(jobs,scene_render_jobs(c,max_frames_per_job=4,**opts))
        self.assertEqual([j["frames"] for j in jobs],[4,3,2])
        self.assertEqual([j["orbit_frame_offset"] for j in jobs],[0,4,7])
    def test_infeasible_rejects_and_job_cap_still_applies(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("orbit",9/24,"orbit"),("A",))])
        with self.assertRaisesRegex(ValueError,"minimum frames"):
            scene_render_jobs(c,min_frames_per_job=2,resolution=(64,64),max_job_pixel_samples=16383)
        with self.assertRaisesRegex(ValueError,"job count limit"):
            scene_render_jobs(c,min_frames_per_job=2,max_jobs=2,resolution=(64,64),max_job_pixel_samples=32768)
