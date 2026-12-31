import unittest,tempfile
from video_engine.render_job_cache import plan_scene_jobs,iter_materialize_scene_jobs,inspect_scene_jobs_cache
class CompatibleOrbitCache(unittest.TestCase):
    def test_reuse_different_valid_guard(self):
        j=dict(camera="orbit",start_frame=0,end_frame_exclusive=2,frames=2,fps=24,orbit_frame_offset=0,orbit_total_frames=8)
        m=dict(schema_version=1,fps=24,poses=[{},{}])
        opts=dict(orbit_degrees=-90,orbit_easing="smooth")
        self.assertEqual(plan_scene_jobs("v",[j],m,max_orbit_step_degrees=20,**opts)["job_keys"],plan_scene_jobs("v",[j],m,max_orbit_step_degrees=25,**opts)["job_keys"])
        calls=[]
        def render(output_path,**kw):calls.append(kw);output_path.write_bytes(b"x");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            for cap in (20,25):
                r=list(iter_materialize_scene_jobs(d,"v",[j],m,renderer=render,reuse_verified_jobs=True,max_orbit_step_degrees=cap,**opts))
            self.assertTrue(r[0]["cache_hit"]);self.assertEqual(len(calls),1)
            self.assertEqual(inspect_scene_jobs_cache(d,"v",[j],m,max_orbit_step_degrees=22,reuse_verified_keys=True,**opts)["hits"],1)
            with self.assertRaisesRegex(ValueError,"budget exceeded"):inspect_scene_jobs_cache(d,"v",[j],m,max_orbit_step_degrees=10,**opts)
