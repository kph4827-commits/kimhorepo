import unittest,tempfile
from unittest.mock import patch
from video_engine import render_job_cache as c
class EasingCache(unittest.TestCase):
    def setUp(self):
        self.j=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24,camera="orbit")
        self.m=dict(schema_version=1,fps=24,poses=[{},{}])
    def test_key_and_reuse_hash(self):
        j,m=self.j,self.m
        self.assertNotEqual(c.plan_scene_jobs("v",[j],m)["job_keys"],c.plan_scene_jobs("v",[j],m,orbit_easing="smooth")["job_keys"])
        def renderer(output_path,**kw):
            self.assertEqual(kw["orbit_easing"],"smooth")
            output_path.write_bytes(b"x");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            c.materialize_scene_job(d,"v",j,m,renderer=renderer,orbit_easing="smooth")
            with patch.object(c,"stage_cache_key",wraps=c.stage_cache_key) as key:
                r=list(c.iter_materialize_scene_jobs(d,"v",[j],m,cache_only=True,reuse_verified_jobs=True,orbit_easing="smooth"))
                self.assertTrue(r[0]["cache_hit"]);self.assertEqual(key.call_count,1)
    def test_invalid(self):
        with self.assertRaises(ValueError):c.plan_scene_jobs("v",[self.j],self.m,orbit_easing="bad")
