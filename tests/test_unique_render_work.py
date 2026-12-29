import tempfile,unittest
from video_engine.render_job_cache import plan_scene_jobs,materialize_scene_jobs
class UniqueRenderWork(unittest.TestCase):
    def test_exact_work_dedup_and_preflight(self):
        a=dict(shoulder=[0,0,0],elbow=[.5,0,0],hand=[1.,0,0])
        b=dict(shoulder=[0,0,0],elbow=[.5,0,0],hand=[.5,.5,0])
        m=dict(schema_version=1,fps=24,poses=[a,b,a,b]*2)
        j=dict(start_frame=0,end_frame_exclusive=4,frames=4,fps=24,camera="wide")
        jobs=[j,dict(j,start_frame=4,end_frame_exclusive=8),dict(j,camera="medium")]
        kw=dict(resolution=(64,64),samples=2,reuse_static_frames=True,reuse_repeated_frames=True)
        r=plan_scene_jobs("v",jobs,m,include_render_work=True,**kw)
        self.assertEqual((r["unique_jobs"],r["unique_rendered_frames"],r["unique_rendered_pixel_samples"]),(2,4,32768))
        calls=[]
        def render(**kw):
            calls.append(1);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"Unique rendered pixel sample budget"):materialize_scene_jobs(d,"v",jobs,m,renderer=render,max_unique_rendered_pixel_samples=32767,**kw)
            self.assertEqual(calls,[])
            entries=materialize_scene_jobs(d,"v",jobs,m,renderer=render,max_unique_rendered_pixel_samples=32768,reuse_verified_jobs=True,**kw)
            self.assertEqual([x["cache_hit"] for x in entries],[False,True,False]);self.assertEqual(len(calls),2)
