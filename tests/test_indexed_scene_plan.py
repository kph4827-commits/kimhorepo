import json,unittest
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan,unpack_scene_render_plan
class IndexedPlanTests(unittest.TestCase):
    def test_roundtrip_smaller(self):
        c=build_frame_scene_contract(["A"],[Scene(Shot("s",10),("A",))])
        jobs=scene_render_jobs(c,max_frames_per_job=8)
        packed=pack_scene_render_plan(jobs,indexed=True)
        self.assertEqual(unpack_scene_render_plan(packed),jobs)
        self.assertLess(len(json.dumps(packed)),len(json.dumps(pack_scene_render_plan(jobs))))
        packed["jobs"][0]["scene_index"]=99
        with self.assertRaises(ValueError):unpack_scene_render_plan(packed)
