import unittest
from unittest.mock import patch
from video_engine import story_scene_contract as m
class IndexedMetadataReuse(unittest.TestCase):
    def test_shared_validation_once_isolated_output(self):
        jobs=[{"scene_id":str(i%2),"fps":24,"camera":"wide","character_ids":["A"],"id":i} for i in range(30)]
        p=m.pack_scene_render_plan(jobs,indexed=True)
        with patch.object(m,"_indexed_scene_metadata",wraps=m._indexed_scene_metadata) as metadata:
            out=m.unpack_scene_render_plan(p)
        self.assertEqual(out,jobs);self.assertEqual(metadata.call_count,2)
        out[0]["character_ids"].append("B")
        self.assertEqual(out[2]["character_ids"],["A"])
        p["scenes"][0]["unknown"]=1
        with self.assertRaises(ValueError):m.unpack_scene_render_plan(p)
