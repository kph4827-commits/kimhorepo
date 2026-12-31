import unittest,tempfile
from video_engine.render_job_cache import materialize_scene_jobs
class RenderBatchBudget(unittest.TestCase):
    def test_preflight_stops_before_render(self):
        job=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24);motion=dict(schema_version=1,fps=24,poses=[{},{}])
        calls=[]
        def render(**kw):calls.append(1);kw["output_path"].write_bytes(b"clip");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"frame budget exceeded"):materialize_scene_jobs(d,"1",[job,job],motion,max_total_frames=3,renderer=render)
            with self.assertRaises(ValueError):materialize_scene_jobs(d,"1",[job,job],motion,max_jobs=1,renderer=render)
            self.assertEqual(calls,[])
            r=materialize_scene_jobs(d,"1",[job,job],motion,max_jobs=2,max_total_frames=4,renderer=render)
            self.assertEqual([x["cache_hit"] for x in r],[False,True])
            self.assertEqual(len(calls),1)

    def test_unsupported_fps_rejected_before_unpack_or_renderer(self):
        from unittest.mock import patch
        from video_engine.render_job_cache import plan_scene_jobs
        for fps in (23,61):
            j=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=fps)
            m=dict(schema_version=1,format="packed_pose_v1",fps=fps,pose_rows=[[0]*9+[False]]*1000)
            with patch("video_engine.arm_ik3d.unpack_render_motion_windows",side_effect=AssertionError("unpacked")):
                with self.assertRaisesRegex(ValueError,"FPS"):plan_scene_jobs("v",[j],m)

    def test_total_sample_budget_before_packed_expansion(self):
        from unittest.mock import patch
        from video_engine.render_job_cache import plan_scene_jobs,inspect_scene_jobs_cache
        j=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24)
        m=dict(schema_version=1,format="packed_pose_v1",fps=24,pose_rows=[[0]*9+[False]]*1000)
        kw=dict(resolution=(64,64),samples=1,max_total_pixel_samples=16383)
        with tempfile.TemporaryDirectory() as d,patch("video_engine.arm_ik3d.unpack_render_motion_windows",side_effect=AssertionError("expanded")):
            for f in (lambda:plan_scene_jobs("v",[j,j],m,**kw),lambda:materialize_scene_jobs(d,"v",[j,j],m,**kw),lambda:inspect_scene_jobs_cache(d,"v",[j,j],m,**kw)):
                with self.assertRaisesRegex(ValueError,"Total pixel sample budget exceeded"):f()
        self.assertEqual(plan_scene_jobs("v",[j,j],m,**{**kw,"max_total_pixel_samples":16384})["jobs"],2)
