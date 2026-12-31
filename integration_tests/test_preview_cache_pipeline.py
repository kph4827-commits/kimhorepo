import tempfile,unittest,shutil
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
from video_engine.render_job_cache import inspect_scene_jobs_cache,materialize_scene_job
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import compare_mp4,_decode_rgb
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class PreviewCachePipeline(unittest.TestCase):
    def test_preview_and_cache_coverage(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,b,a,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        packed=pack_motion_contract(motion)
        self.assertIsNotNone(motion_speed_report(packed,include_peak_frames=True)["hands"]["primary"]["peak_speed_frame"])
        idx=FrameTimeline(ShotTimeline([Shot("studio",4/24,camera="wide")]))
        job=next(idx.iter_render_jobs(0,4,camera_override="medium"));original=next(idx.iter_render_jobs(0,4))
        reports=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw);reports.append(r);return r
        settings=dict(resolution=(64,64),samples=1,reuse_static_frames=True,reuse_repeated_frames=True,crf=28,encode_preset="veryfast")
        with tempfile.TemporaryDirectory() as d:
            r=materialize_scene_job(d,"1",job,packed,renderer=renderer,**settings)
            summary=inspect_scene_jobs_cache(d,"1",[job,original],packed,**settings)
            self.assertEqual((summary["hits"],summary["misses"],summary["missing_job_indices"]),(1,1,[1]))
            self.assertEqual(reports[0]["rendered_frames"],2)
            q=compare_mp4(r["path"],_decode_rgb(r["path"],64,64),max_frames=4,pixel_error_threshold=0,max_error_pixel_fraction=0)
            self.assertTrue(q["passed"]);self.assertEqual(q["worst_error_pixel_fraction"],0)
            print("PREVIEW_CACHE frames=4 rendered=2 input_bytes=%d hits=1 misses=1"%reports[0]["motion_input_bytes"])
