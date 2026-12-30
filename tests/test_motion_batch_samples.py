import unittest
from video_engine.blender_smoke import recommend_motion_batch_samples

class BatchSamples(unittest.TestCase):
    def test_exact_repeat_and_orbit(self):
        a=dict(shoulder=[0,0,0],elbow=[.5,0,0],hand=[1.,0,0])
        b=dict(shoulder=[0,0,0],elbow=[.5,0,0],hand=[.5,.5,0])
        m=dict(schema_version=1,fps=24,poses=[a,b,a,b])
        clips=[dict(motion=m),dict(motion=m,camera="orbit")]
        kw=dict(resolution=(64,64),target_samples=4,min_samples=2,reuse_static_frames=True,reuse_repeated_frames=True)
        r=recommend_motion_batch_samples(iter(clips),max_rendered_pixel_samples=49152,**kw)
        self.assertEqual(r["job_rendered_frames"],[2,4])
        self.assertEqual((r["samples"],r["planned_pixel_samples"]),(2,49152))
        with self.assertRaisesRegex(ValueError,"Minimum batch"):recommend_motion_batch_samples(clips,max_rendered_pixel_samples=49151,**kw)
        with self.assertRaises(ValueError):recommend_motion_batch_samples([],max_rendered_pixel_samples=49152,**kw)

    def test_priority_spends_only_leftover(self):
        pose=dict(shoulder=[0,0,0],elbow=[.5,0,0],hand=[1.,0,0])
        clips=[dict(motion=dict(schema_version=1,fps=24,poses=[pose]*n),priority=p) for n,p in ((2,10),(4,1))]
        opts=dict(resolution=(64,64),target_samples=4,min_samples=2,max_rendered_pixel_samples=65536)
        baseline=recommend_motion_batch_samples(clips,**opts)
        r=recommend_motion_batch_samples(clips,**opts,prioritize_clips=True)
        self.assertEqual(baseline["planned_pixel_samples"],49152)
        self.assertEqual(r["job_samples"],[4,2])
        self.assertEqual(r["planned_pixel_samples"],65536)
        self.assertEqual(r["remaining_pixel_samples"],0)
        self.assertEqual(r["output_pixel_samples"],65536)
        clips[0]["priority"]=True
        with self.assertRaisesRegex(ValueError,"priority"):
            recommend_motion_batch_samples(clips,**opts,prioritize_clips=True)


    def test_options_match_actual_cpu_render_and_orbit(self):
        import shutil
        from video_engine.blender_smoke import render_blender_motion_smoke
        a=dict(shoulder=[.6,0,1.65],elbow=[.7,0,1.15],hand=[1.,0,.9])
        m=dict(schema_version=1,fps=24,poses=[a,a])
        clips=[dict(motion=m,priority=10),dict(motion=m,camera="orbit")]
        opts=dict(resolution=(64,64),target_samples=3,min_samples=1,max_rendered_pixel_samples=20480,
                  reuse_static_frames=True,prioritize_clips=True,include_job_options=True)
        r=recommend_motion_batch_samples(clips,**opts)
        first,second=r["job_options"]
        self.assertEqual(r["job_samples"],[3,1])
        self.assertTrue(first["reuse_static_frames"]);self.assertFalse(second["reuse_static_frames"])
        self.assertEqual(sum(o["max_rendered_pixel_samples"] for o in r["job_options"]),r["planned_pixel_samples"])
        if not shutil.which("blender"):self.skipTest("Blender unavailable")
        report=render_blender_motion_smoke(motion=m,**first)
        self.assertEqual((report["status"],report["samples"],report["rendered_frames"]),("pass",3,1))
        self.assertEqual(report["planned_rendered_pixel_samples"],12288)

    def test_continuous_orbit_options_and_actual_second_clip(self):
        import shutil
        from video_engine.blender_smoke import plan_orbit_camera,render_blender_motion_smoke
        a=dict(shoulder=[.6,0,1.65],elbow=[.7,0,1.15],hand=[1.,0,.9])
        m=dict(schema_version=1,fps=24,poses=[a,a])
        clips=[dict(motion=m,camera="orbit",orbit_frame_offset=i,orbit_total_frames=4,
                    orbit_degrees=30,orbit_easing="smooth",max_orbit_step_degrees=15) for i in (0,2)]
        kw=dict(resolution=(64,64),target_samples=1,max_rendered_pixel_samples=16384,include_job_options=True)
        result=recommend_motion_batch_samples(clips,**kw)
        job=result["job_options"][1]
        self.assertEqual((job["orbit_frame_offset"],job["orbit_total_frames"],job["orbit_degrees"]),(2,4,30))
        expected=plan_orbit_camera(frames=2,orbit_frame_offset=2,orbit_total_frames=4,orbit_degrees=30,orbit_easing="smooth")
        with self.assertRaisesRegex(ValueError,"orbit frame window"):
            recommend_motion_batch_samples([dict(clips[1],orbit_frame_offset=3)],**kw)
        with self.assertRaisesRegex(ValueError,"require orbit"):
            recommend_motion_batch_samples([dict(clips[1],camera="wide")],**kw)
        if not shutil.which("blender"):self.skipTest("Blender unavailable")
        report=render_blender_motion_smoke(motion=m,**job,min_motion_change=0)
        self.assertEqual(report["rendered_frames"],2)
        self.assertAlmostEqual(report["orbit_first_degrees"],expected["angles"][0])
        self.assertAlmostEqual(report["orbit_last_degrees"],expected["angles"][1])

    def test_per_clip_appearance_and_encoded_cpu_sample(self):
        import shutil
        from video_engine.blender_smoke import render_blender_motion_smoke
        a=dict(shoulder=[.6,0,1.65],elbow=[.7,0,1.15],hand=[1.,0,.9])
        m=dict(schema_version=1,fps=24,poses=[a,a])
        clips=[dict(motion=m,lighting="studio",surface_style="matte_ceramic",light_energy_scale=1.1,edge_bevel=.02)]
        kw=dict(resolution=(64,64),target_samples=1,max_rendered_pixel_samples=4096,reuse_static_frames=True,include_job_options=True)
        job=recommend_motion_batch_samples(clips,**kw)["job_options"][0]
        self.assertEqual((job["lighting"],job["surface_style"],job["light_energy_scale"]),("studio","matte_ceramic",1.1))
        with self.assertRaisesRegex(ValueError,"light energy"):
            recommend_motion_batch_samples([dict(clips[0],light_energy_scale=2)],**kw)
        if not shutil.which("blender") or not shutil.which("ffmpeg"):self.skipTest("Blender or FFmpeg unavailable")
        report=render_blender_motion_smoke(motion=m,encode=True,**job)
        self.assertEqual((report["status"],report["encoded"]["codec"],report["encoded"]["frames"]),("pass","h264",2))
        self.assertEqual(report["encoded"]["fps"],24)
        self.assertEqual(report["rendered_frames"],1)
