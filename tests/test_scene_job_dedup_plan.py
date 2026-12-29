import unittest
from unittest.mock import patch
from video_engine.render_job_cache import plan_scene_jobs,stage_cache_key
class DedupPlan(unittest.TestCase):
    def test_group_same_render_input(self):
        j=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24,camera="wide")
        motion=dict(schema_version=1,fps=24,poses=[{"i":0},{"i":1},{"i":0},{"i":1}])
        jobs=[j,dict(j,shot_name="other"),dict(j,start_frame=2,end_frame_exclusive=4)]
        with patch("video_engine.render_job_cache.stage_cache_key",wraps=stage_cache_key) as key:
            r=plan_scene_jobs("1",jobs,motion,max_unique_jobs=1)
            self.assertEqual(key.call_count,2)
        self.assertEqual(r["unique_jobs"],1);self.assertEqual(r["groups"][0]["job_indices"],[0,1,2])
        with self.assertRaisesRegex(ValueError,"Unique render job budget"):plan_scene_jobs("1",[j,dict(j,camera="close")],motion,max_unique_jobs=1)
