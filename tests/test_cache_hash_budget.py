import tempfile,unittest
from unittest.mock import patch
from video_engine import stage_artifact
from video_engine.render_job_cache import materialize_render_job,materialize_scene_jobs
class CacheBudgetTests(unittest.TestCase):
    def test_one_hash_per_miss_or_hit(self):
        def render(p):p.write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d,patch.object(stage_artifact,"fingerprint_stage_artifact",wraps=stage_artifact.fingerprint_stage_artifact) as hash_file:
            a=materialize_render_job(d,"1",{},render)
            self.assertEqual(hash_file.call_count,1)
            b=materialize_render_job(d,"1",{},render)
            self.assertEqual(hash_file.call_count,2)
            self.assertEqual(a["manifest"],b["manifest"])
    def test_batch_reuses_identical_job(self):
        job={"start_frame":0,"end_frame_exclusive":2,"frames":2,"fps":24}
        motion={"schema_version":1,"fps":24,"poses":[0,1]}
        calls=[]
        def render(**kw):calls.append(1);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            r=materialize_scene_jobs(d,"1",[job,job],motion,renderer=render)
            self.assertEqual([x["cache_hit"] for x in r],[False,True]);self.assertEqual(len(calls),1)
