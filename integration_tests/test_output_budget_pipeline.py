import shutil,tempfile,unittest
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
from video_engine.render_job_cache import materialize_scene_job
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import compare_mp4,_decode_rgb
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class OutputBudgetPipeline(unittest.TestCase):
    def test_output_file_and_cache_gate(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,a,b,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        packed=pack_motion_contract(motion)
        self.assertEqual(motion_speed_report(packed,max_clamped_fraction=1),motion_speed_report(motion,max_clamped_fraction=1))
        shot=Shot("studio",4/24,camera="medium")
        _,start,end,_=next(FrameTimeline(ShotTimeline([shot])).iter_batches(0,4,max_batches=1))
        job=dict(start_frame=start,end_frame_exclusive=end,frames=end-start,fps=24,camera=shot.camera)
        reports=[]
        def renderer(**kwargs):
            r=render_blender_motion_smoke(**kwargs,max_output_bytes=100000);reports.append(r);return r
        settings=dict(resolution=(64,64),samples=1,lighting="studio",reuse_static_frames=True,reuse_repeated_frames=True,crf=28,encode_preset="veryfast")
        with tempfile.TemporaryDirectory() as d:
            r=materialize_scene_job(d,"1",job,packed,renderer=renderer,max_output_bytes=100000,**settings)
            size=r["path"].stat().st_size
            hit=materialize_scene_job(d,"1",job,packed,cache_only=True,max_output_bytes=size,**settings)
            self.assertTrue(hit["cache_hit"]);self.assertEqual(reports[0]["encoded"]["bytes"],size)
            with self.assertRaisesRegex(ValueError,"budget exceeded"):materialize_scene_job(d,"1",job,packed,cache_only=True,max_output_bytes=size-1,**settings)
            q=compare_mp4(r["path"],_decode_rgb(r["path"],64,64),max_frames=4,min_psnr_db=50)
            self.assertTrue(q["passed"]);self.assertTrue(q["exact"])
            print("OUTPUT_BUDGET frames=4 rendered=%d bytes=%d cache_hit=True over_budget_rejected=True"%(reports[0]["rendered_frames"],size))
