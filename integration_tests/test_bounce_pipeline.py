import shutil,tempfile,unittest
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
from video_engine.render_job_cache import materialize_scene_job
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import compare_mp4,_decode_rgb
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class BouncePipeline(unittest.TestCase):
    def test_batch_render_and_cache(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,a,b,b,a],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        packed=pack_motion_contract(motion)
        self.assertEqual(motion_speed_report(packed,max_path_length=10),motion_speed_report(motion,max_path_length=10))
        shot=Shot("studio",5/24,camera="medium")
        batches=list(FrameTimeline(ShotTimeline([shot])).iter_batches(0,5,max_frames=4,min_frames=2))
        self.assertEqual([(s,e) for _,s,e,_ in batches],[(0,3),(3,5)])
        reports=[]
        def renderer(**kwargs):
            r=render_blender_motion_smoke(**kwargs);reports.append(r);return r
        settings=dict(resolution=(64,64),samples=2,max_bounces=2,lighting="studio",reuse_static_frames=True,reuse_repeated_frames=True,crf=28,encode_preset="veryfast")
        with tempfile.TemporaryDirectory() as d:
            for _,start,end,_ in batches:
                job=dict(start_frame=start,end_frame_exclusive=end,frames=end-start,fps=24,camera=shot.camera)
                r=materialize_scene_job(d,"1",job,packed,renderer=renderer,**settings)
                hit=materialize_scene_job(d,"1",job,packed,cache_only=True,**settings)
                self.assertTrue(hit["cache_hit"]);self.assertEqual(reports[-1]["max_bounces"],2)
                q=compare_mp4(r["path"],_decode_rgb(r["path"],64,64),max_frames=end-start,max_frame_mae=0,max_bad_frame_fraction=0,max_consecutive_bad_frames=0)
                self.assertTrue(q["passed"]);self.assertEqual(q["frames"],end-start)
            print("BOUNCE_PIPELINE frames=5 batches=3+2 rendered=%d cache_hits=2 bad_run=0"%sum(x["rendered_frames"] for x in reports))
