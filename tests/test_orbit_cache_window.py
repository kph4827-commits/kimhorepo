import unittest,tempfile
from video_engine.render_job_cache import plan_scene_jobs,materialize_scene_job
class OrbitCacheWindow(unittest.TestCase):
    def setUp(self):
        self.j=dict(start_frame=0,end_frame_exclusive=2,frames=2,fps=24,camera="orbit")
        self.motion=dict(schema_version=1,fps=24,poses=[{},{}])
    def test_identity_and_forwarding(self):
        j=self.j;m=self.motion
        a=dict(j,orbit_frame_offset=0,orbit_total_frames=4)
        b=dict(j,orbit_frame_offset=2,orbit_total_frames=4)
        self.assertEqual(plan_scene_jobs("1",[a,b,a],m)["unique_jobs"],2)
        self.assertNotEqual(plan_scene_jobs("1",[a],m)["job_keys"],plan_scene_jobs("1",[a],m,orbit_degrees=-90)["job_keys"])
        self.assertEqual(plan_scene_jobs("1",[j,dict(j,orbit_frame_offset=0,orbit_total_frames=2)],m)["unique_jobs"],1)
        with tempfile.TemporaryDirectory() as d:
            def renderer(output_path,**kw):
                self.assertEqual((kw["orbit_frame_offset"],kw["orbit_total_frames"],kw["orbit_degrees"]),(2,4,-90))
                output_path.write_bytes(b"x");return {"status":"pass"}
            self.assertFalse(materialize_scene_job(d,"1",b,m,renderer=renderer,orbit_degrees=-90)["cache_hit"])
    def test_invalid_phase(self):
        for j in (dict(self.j,orbit_frame_offset=1),dict(self.j,orbit_frame_offset=3,orbit_total_frames=4),dict(self.j,camera="wide",orbit_frame_offset=0,orbit_total_frames=4)):
            with self.assertRaises(ValueError):plan_scene_jobs("1",[j],self.motion)
