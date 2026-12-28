import unittest
from video_engine.story_scene_contract import pack_scene_render_plan,unpack_scene_render_plan
class ScalarJobCopy(unittest.TestCase):
    def test_scalar_fast_path_preserves_nested_isolation(self):
        jobs=[{"scene_id":"s","fps":24,"camera":"wide","character_ids":["A"],"id":i,"transition":None,"extra":{"a":[1,2]}} for i in range(3)]
        for indexed in (False,True):
            packed=pack_scene_render_plan(jobs,indexed=indexed)
            out=unpack_scene_render_plan(packed)
            self.assertEqual(out,jobs)
            out[0]["extra"]["a"].append(3)
            self.assertEqual(packed["jobs"][0]["extra"]["a"],[1,2])
            packed["jobs"][0]["extra"]["a"].append(4)
            self.assertEqual(jobs[0]["extra"]["a"],[1,2])
