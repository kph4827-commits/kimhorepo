import unittest,tempfile
from unittest.mock import patch
from video_engine import render_job_cache as c
class VerifiedJobReuse(unittest.TestCase):
    def test_reuse_and_budget(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        motion=dict(schema_version=1,fps=24,poses=[{"i":0},{"i":1}])
        def renderer(output_path,**kw):
            output_path.write_bytes(b"artifact");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d,patch.object(c,"_materialize_prepared",wraps=c._materialize_prepared) as call:
            it=c.iter_materialize_scene_jobs(d,"v",[job]*3,motion,renderer=renderer,reuse_verified_jobs=True,max_cache_misses=1)
            first=next(it);first["manifest"]["artifact"]["bytes"]=0
            rest=list(it);self.assertEqual(call.call_count,1)
            self.assertEqual([r["manifest"]["artifact"]["bytes"] for r in rest],[8,8])
            self.assertTrue(all(r["cache_hit"] for r in rest))
            with self.assertRaisesRegex(ValueError,"Output byte budget"):list(c.iter_materialize_scene_jobs(d,"v",[job]*2,motion,renderer=renderer,reuse_verified_jobs=True,max_total_output_bytes=12))
    def test_default_rechecks(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        motion=dict(schema_version=1,fps=24,poses=[{},{}])
        def renderer(output_path,**kw):output_path.write_bytes(b"x");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d,patch.object(c,"_materialize_prepared",wraps=c._materialize_prepared) as call:
            list(c.iter_materialize_scene_jobs(d,"v",[job]*3,motion,renderer=renderer));self.assertEqual(call.call_count,3)
