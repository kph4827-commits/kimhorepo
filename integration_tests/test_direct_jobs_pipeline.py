import tempfile,unittest,shutil
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
from video_engine.render_job_cache import iter_materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import compare_mp4,_decode_rgb
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class DirectJobsPipeline(unittest.TestCase):
    def test_render_direct_and_resume(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,b,a,b,a],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        packed=pack_motion_contract(motion)
        self.assertTrue(motion_speed_report(packed,max_bone_variation=.00001)["passed"])
        idx=FrameTimeline(ShotTimeline([Shot("studio",5/24,camera="medium")]))
        jobs=list(idx.iter_render_jobs(0,5,max_frames=4))
        reports=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw);reports.append(r);return r
        settings=dict(resolution=(64,64),samples=1,reuse_static_frames=True,reuse_repeated_frames=True,crf=28,encode_preset="veryfast")
        with tempfile.TemporaryDirectory() as d:
            clips=list(iter_materialize_scene_jobs(d,"1",jobs,packed,renderer=renderer,max_total_output_bytes=100000,**settings))
            n=sum(x["manifest"]["artifact"]["bytes"] for x in clips)
            hits=list(iter_materialize_scene_jobs(d,"1",jobs,packed,cache_only=True,max_total_output_bytes=n,**settings))
            self.assertTrue(all(x["cache_hit"] for x in hits))
            for clip,job in zip(clips,jobs):
                q=compare_mp4(clip["path"],_decode_rgb(clip["path"],64,64),max_frames=job["frames"],min_frame_psnr_db=50)
                self.assertTrue(q["passed"])
            print("DIRECT_JOBS frames=5 jobs=2 rendered=%d validated_geometries=%d bytes=%d hits=2"%(sum(x["rendered_frames"] for x in reports),sum(x["validated_motion_geometries"] for x in reports),n))
