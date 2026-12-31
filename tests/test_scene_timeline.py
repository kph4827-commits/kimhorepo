import unittest
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,summarize_scene_job_timeline
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
class SceneTimelineTests(unittest.TestCase):
    def setUp(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("one",6/24),("A",)),Scene(Shot("two",3/24),("A",))])
        self.jobs=scene_render_jobs(c,max_frames_per_job=3,min_frames_per_job=2)
    def test_scene_cut_and_continuation(self):
        p=summarize_scene_job_timeline(self.jobs)
        self.assertEqual(p["fps"],24);self.assertEqual(p["frames"],9);self.assertEqual(p["job_frames"],[3,3,3])
        self.assertEqual(p["boundaries"],[3,6]);self.assertEqual(p["continuation_boundaries"],[3]);self.assertEqual(p["scene_cut_boundaries"],[6])
    def test_gaps_fps_limits(self):
        for changes,reason in (({"start_frame":4},"bounds"),({"fps":30},"FPS")):
            jobs=[self.jobs[0],{**self.jobs[1],**changes}]
            with self.assertRaisesRegex(ValueError,reason):summarize_scene_job_timeline(jobs)
        with self.assertRaisesRegex(ValueError,"frame budget"):summarize_scene_job_timeline(self.jobs,max_total_frames=8)
        with self.assertRaisesRegex(ValueError,"job count"):summarize_scene_job_timeline(self.jobs,max_jobs=2)
