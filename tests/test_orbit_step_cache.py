import unittest,tempfile
from video_engine.render_job_cache import plan_scene_jobs,materialize_scene_job
class OrbitStepCache(unittest.TestCase):
    def test_guard_and_forward(self):
        j=dict(camera="orbit",start_frame=0,end_frame_exclusive=2,frames=2,fps=24,orbit_frame_offset=0,orbit_total_frames=8)
        m=dict(schema_version=1,fps=24,poses=[{},{}])
        with self.assertRaisesRegex(ValueError,"budget exceeded"):plan_scene_jobs("v",[j],m,orbit_degrees=-90,orbit_easing="smooth",max_orbit_step_degrees=10)
        def render(output_path,**kw):
            self.assertEqual(kw["max_orbit_step_degrees"],20);output_path.write_bytes(b"x");return {"status":"pass"}
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(materialize_scene_job(d,"v",j,m,renderer=render,orbit_degrees=-90,orbit_easing="smooth",max_orbit_step_degrees=20)["cache_hit"])
            with self.assertRaisesRegex(ValueError,"budget exceeded"):materialize_scene_job(d,"v",j,m,renderer=render,orbit_degrees=-90,orbit_easing="smooth",max_orbit_step_degrees=10)
