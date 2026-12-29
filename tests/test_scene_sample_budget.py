import unittest
from video_engine.story_scene_contract import build_frame_scene_contract,summarize_scene_render_budget
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
class SceneSampleBudget(unittest.TestCase):
    def test_workload(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("orbit",8/24,"orbit"),("A",))])
        r=summarize_scene_render_budget(c,resolution=(64,64),samples=2,max_pixel_samples=65535)
        self.assertEqual(r["pixel_samples"],65536);self.assertFalse(r["passed"])
        self.assertTrue(summarize_scene_render_budget(c,resolution=(64,64),samples=2,max_pixel_samples=65536)["passed"])

    def test_peak_job_matches_split_policy(self):
        from video_engine.story_scene_contract import scene_render_jobs
        c=build_frame_scene_contract(["A"],[Scene(Shot("one",5/24),("A",)),Scene(Shot("two",3/24),("A",))])
        for maximum,minimum in ((4,2),(3,1),(8,1)):
            jobs=scene_render_jobs(c,max_frames_per_job=maximum,min_frames_per_job=minimum)
            r=summarize_scene_render_budget(c,max_frames_per_job=maximum,min_frames_per_job=minimum,resolution=(64,64),samples=2)
            peak=max(j["frames"] for j in jobs)
            self.assertEqual(r["peak_job_frames"],peak)
            self.assertEqual(r["peak_job_raw_rgb_bytes"],peak*64*64*3)
            self.assertEqual(r["peak_job_pixel_samples"],peak*64*64*2)

    def test_peak_limits_are_independent_of_total_limits(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("orbit",8/24,"orbit"),("A",))])
        settings=dict(resolution=(64,64),samples=2,max_frames_per_job=4)
        self.assertTrue(summarize_scene_render_budget(c,**settings,max_job_pixel_samples=32768,max_job_raw_rgb_bytes=49152)["passed"])
        r=summarize_scene_render_budget(c,**settings,max_job_pixel_samples=32767,max_job_raw_rgb_bytes=49152)
        self.assertFalse(r["passed"]);self.assertFalse(r["peak_job_pixel_sample_budget_passed"]);self.assertTrue(r["peak_job_rgb_budget_passed"])
        self.assertFalse(summarize_scene_render_budget(c,**settings,max_job_raw_rgb_bytes=49151)["passed"])
        for invalid in (True,0,1.5):
            with self.assertRaisesRegex(ValueError,"per-job"):summarize_scene_render_budget(c,**settings,max_job_pixel_samples=invalid)

    def test_recommend_frame_limit_then_split(self):
        from video_engine.story_scene_contract import recommend_scene_job_frame_limit,scene_render_jobs
        c=build_frame_scene_contract(["A"],[Scene(Shot("orbit",9/24,"orbit"),("A",))])
        opts=dict(resolution=(64,64),samples=2,max_job_raw_rgb_bytes=49152,max_job_pixel_samples=32768)
        cap=recommend_scene_job_frame_limit(**opts)
        self.assertEqual(cap,4)
        jobs=scene_render_jobs(c,max_frames_per_job=cap,min_frames_per_job=2,continuous_orbit=True)
        self.assertEqual([j["frames"] for j in jobs],[4,3,2])
        self.assertEqual([j["orbit_frame_offset"] for j in jobs],[0,4,7])
        self.assertTrue(summarize_scene_render_budget(c,max_frames_per_job=cap,min_frames_per_job=2,**opts)["passed"])
        with self.assertRaisesRegex(ValueError,"minimum frames"):
            recommend_scene_job_frame_limit(resolution=(64,64),max_job_pixel_samples=16383)
