import tempfile
import unittest
from unittest.mock import patch
from video_engine import render_job_cache as c


class PreflightIdentityReuse(unittest.TestCase):
    def setUp(self):
        a=dict(shoulder=[0,0,0],elbow=[.5,0,0],hand=[1.,0,0])
        b=dict(shoulder=[0,0,0],elbow=[.5,0,0],hand=[.5,.5,0])
        self.motion=dict(schema_version=1,fps=24,poses=[a,b,a,b])
        self.job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        self.opts=dict(resolution=(64,64),samples=1,max_unique_rendered_pixel_samples=32768)

    def test_repeated_identity_prepared_once_default_verification_preserved(self):
        jobs=[self.job,dict(self.job,shot_name="another"),dict(self.job,start_frame=2,end_frame_exclusive=4)]
        calls=[]
        def render(**kwargs):
            calls.append(1);kwargs["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d, patch.object(c,"_prepare_scene_job",wraps=c._prepare_scene_job) as prep, patch.object(c,"stage_cache_key",wraps=c.stage_cache_key) as key, patch.object(c,"_materialize_prepared",wraps=c._materialize_prepared) as mat:
            result=c.materialize_scene_jobs(d,"v",jobs,self.motion,renderer=render,**self.opts)
            self.assertEqual((prep.call_count,key.call_count,mat.call_count,len(calls)),(2,2,3,1))
            self.assertEqual([r["cache_hit"] for r in result],[False,True,True])
            self.assertEqual(len({r["manifest"]["cache_key"] for r in result}),1)

    def test_camera_and_orbit_phase_not_deduplicated(self):
        jobs=[dict(self.job,camera="orbit",orbit_frame_offset=i,orbit_total_frames=4) for i in (0,2)]
        def render(**kwargs):
            kwargs["output_path"].write_bytes(str(kwargs.get("orbit_frame_offset",0)).encode());return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            result=c.materialize_scene_jobs(d,"v",jobs,self.motion,renderer=render,**self.opts)
            self.assertEqual([r["path"].read_bytes() for r in result],[b"0",b"2"])
            self.assertTrue(all(not r["cache_hit"] for r in result))

    def test_invalid_duplicate_metadata_fails_before_output(self):
        jobs=[self.job,dict(self.job,orbit_frame_offset=0)]
        with tempfile.TemporaryDirectory() as d, patch.object(c,"_materialize_prepared",side_effect=AssertionError("materialized")):
            with self.assertRaisesRegex(ValueError,"orbit frame window"):
                c.materialize_scene_jobs(d,"v",jobs,self.motion,**self.opts)


if __name__ == "__main__":
    unittest.main()
