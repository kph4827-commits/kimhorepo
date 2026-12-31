import json,unittest
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan,unpack_scene_render_plan
class PackedPlanTests(unittest.TestCase):
    def test_roundtrip(self):
        c=build_frame_scene_contract(["A","B"],[Scene(Shot("s",10,camera="medium"),("A","B"))])
        j=scene_render_jobs(c,max_frames_per_job=8)
        p=pack_scene_render_plan(j)
        self.assertEqual(unpack_scene_render_plan(json.loads(json.dumps(p))),j)
        self.assertLess(len(json.dumps(p)),len(json.dumps(j)))
