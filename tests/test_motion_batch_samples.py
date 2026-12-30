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
