import unittest
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
class JobDirectionTests(unittest.TestCase):
    def test_camera_transition_only_at_scene_start(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("one",1,camera="tracking",transition="fade"),("A",))])
        jobs=scene_render_jobs(c,max_frames_per_job=8)
        self.assertEqual([j["camera"] for j in jobs],["tracking"]*3)
        self.assertEqual([j["transition"] for j in jobs],["fade",None,None])
        self.assertEqual(jobs,scene_render_jobs(c,max_frames_per_job=8))
