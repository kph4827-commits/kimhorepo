import tempfile,unittest,shutil
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
from video_engine.render_job_cache import inspect_scene_cache,materialize_scene_job
from video_engine.blender_smoke import render_blender_motion_smoke,plan_render_geometry
from video_engine.decoded_quality import compare_mp4,_decode_rgb
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class PlannedReusePipeline(unittest.TestCase):
    def test_planned_render_and_cache_inspect(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,b,a,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        packed=pack_motion_contract(motion)
        self.assertTrue(motion_speed_report(packed,max_shoulder_speed=0)["passed"])
        idx=FrameTimeline(ShotTimeline([Shot("studio",4/24,camera="medium")]))
        self.assertEqual(idx.summarize_render_jobs(0,4)["jobs"],1)
        job=next(idx.iter_render_jobs(0,4))
        plan=plan_render_geometry(frames=4,motion=motion,reuse_static_frames=True,reuse_repeated_frames=True)
        self.assertEqual(plan["reuse_sources"],[None,None,0,1])
        reports=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw);reports.append(r);return r
        settings=dict(resolution=(64,64),samples=1,reuse_static_frames=True,reuse_repeated_frames=True,crf=28,encode_preset="veryfast")
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(inspect_scene_cache(d,"1",job,packed,**settings)["cache_hit"])
            r=materialize_scene_job(d,"1",job,packed,renderer=renderer,**settings)
            self.assertTrue(inspect_scene_cache(d,"1",job,packed,**settings)["cache_hit"])
            self.assertEqual(reports[0]["rendered_frames"],2)
            q=compare_mp4(r["path"],_decode_rgb(r["path"],64,64),max_frames=4,pixel_error_threshold=0,max_error_pixel_fraction=0)
            self.assertTrue(q["passed"]);self.assertEqual(q["error_pixels"],0)
            print("PLANNED_REUSE frames=4 rendered=2 source_map=[None,None,0,1] verified_cache_hit=True")
