import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from video_engine.render_job_cache import materialize_scene_job
class OutputBudgetCache(unittest.TestCase):
    def test_reject_and_same_key(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}]);calls=[]
        def render(**kw):
            calls.append(kw);kw["output_path"].write_bytes(b"12345");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"budget exceeded"):
                materialize_scene_job(d,"1",job,motion,renderer=render,max_output_bytes=4)
            self.assertEqual(list(Path(d).iterdir()),[])
            a=materialize_scene_job(d,"1",job,motion,renderer=render,max_output_bytes=5)
            b=materialize_scene_job(d,"1",job,motion,cache_only=True,max_output_bytes=6)
            self.assertEqual(a["path"],b["path"]);self.assertEqual(len(calls),2)
            with patch("video_engine.render_job_cache.verify_stage_artifact",side_effect=AssertionError("unnecessary hash")):
                with self.assertRaisesRegex(ValueError,"budget exceeded"):materialize_scene_job(d,"1",job,motion,cache_only=True,max_output_bytes=4)
