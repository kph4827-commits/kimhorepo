import tempfile,unittest,shutil
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
from video_engine.render_job_cache import iter_materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke,plan_render_geometry
from video_engine.decoded_quality import compare_mp4,_decode_rgb
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class SelectedPipeline(unittest.TestCase):
    def test_selected_render(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,b,a,a,b,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        packed=pack_motion_contract(motion)
        self.assertEqual(motion_speed_report(packed,max_elbow_speed=100),motion_speed_report(motion,max_elbow_speed=100))
        idx=FrameTimeline(ShotTimeline([Shot("skip",2/24),Shot("selected",4/24,camera="medium")]))
        jobs=list(idx.iter_render_jobs(0,6,shot_names=["selected"],max_jobs=1))
        reports=[]
        def renderer(**kw):
            plan=plan_render_geometry(frames=kw["frames"],fps=kw["fps"],motion=kw["motion"],reuse_static_frames=True,reuse_repeated_frames=True)
            r=render_blender_motion_smoke(**kw);reports.append(r)
            self.assertEqual(r["rendered_frames"],plan["planned_rendered_frames"]);return r
        settings=dict(resolution=(64,64),samples=1,reuse_static_frames=True,reuse_repeated_frames=True,crf=28,encode_preset="veryfast")
        with tempfile.TemporaryDirectory() as d:
            clips=list(iter_materialize_scene_jobs(d,"1",jobs,packed,renderer=renderer,max_cache_misses=1,**settings))
            hits=list(iter_materialize_scene_jobs(d,"1",jobs,packed,max_cache_misses=0,**settings))
            self.assertTrue(hits[0]["cache_hit"]);self.assertEqual(len(reports),1)
            q=compare_mp4(clips[0]["path"],_decode_rgb(clips[0]["path"],64,64),region_px=(16,16,48,48),max_frames=4,min_frame_psnr_db=50)
            self.assertTrue(q["passed"]);self.assertEqual(q["frames"],4)
            print("SELECTED_PIPELINE frames=4 rendered=%d region=32x32 cached=1"%(reports[0]["rendered_frames"]))
