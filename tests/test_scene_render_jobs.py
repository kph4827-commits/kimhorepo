import unittest
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
class RenderJobTests(unittest.TestCase):
    def test_split_and_coverage(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("one",1),("A",)),Scene(Shot("two",.5),("A",))])
        jobs=scene_render_jobs(c,max_frames_per_job=8)
        self.assertEqual([j["frames"] for j in jobs],[8,8,8,8,4])
        self.assertEqual(jobs,scene_render_jobs(c,max_frames_per_job=8))
        self.assertEqual(sum(j["frames"] for j in jobs),36)
        c["scenes"][1]["start_frame"]+=1
        with self.assertRaises(ValueError):scene_render_jobs(c)
