import unittest
from video_engine.story_scene_contract import pack_scene_render_plan,unpack_scene_render_plan
class OnePassPacking(unittest.TestCase):
    def test_repeated_nonadjacent_scenes(self):
        jobs=[{"scene_id":s,"fps":24,"camera":"wide","character_ids":["A"],"id":i} for i,s in enumerate(("b","a","b","c","a"))]
        packed=pack_scene_render_plan(jobs,indexed=True)
        self.assertEqual([r["scene_index"] for r in packed["jobs"]],[0,1,0,2,1])
        self.assertEqual(unpack_scene_render_plan(packed),jobs)
        packed["scenes"][0]["character_ids"].append("B")
        self.assertEqual(jobs[0]["character_ids"],["A"])
