import tempfile,unittest,shutil
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
from video_engine.render_job_cache import inspect_scene_jobs_cache,iter_materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import compare_mp4,_decode_rgb
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class BoundedPreviewPipeline(unittest.TestCase):
    def test_bounded_preview(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,b,a,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        packed=pack_motion_contract(motion)
        self.assertTrue(motion_speed_report(packed,max_idle_fraction=0,min_path_length=.1)["passed"])
        idx=FrameTimeline(ShotTimeline([Shot("studio",4/24,camera="wide")]))
        self.assertEqual(idx.summarize_render_jobs(0,4,include_shots=True)["shot_frames"],{"studio":4})
        jobs=list(idx.iter_render_jobs(0,4,camera_override="medium",max_total_frames=4))
        reports=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw,max_motion_input_bytes=2048,max_unique_geometries=4);reports.append(r);return r
        settings=dict(resolution=(64,64),samples=1,reuse_static_frames=True,reuse_repeated_frames=True,crf=28,encode_preset="veryfast")
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(inspect_scene_jobs_cache(d,"1",jobs,packed,max_total_frames=4,**settings)["misses"],1)
            r=list(iter_materialize_scene_jobs(d,"1",jobs,packed,max_total_frames=4,renderer=renderer,**settings))[0]
            self.assertEqual(inspect_scene_jobs_cache(d,"1",jobs,packed,max_total_frames=4,**settings)["hits"],1)
            q=compare_mp4(r["path"],_decode_rgb(r["path"],64,64),max_frames=4,pixel_error_threshold=0,max_error_pixel_fraction=0,max_worst_error_pixel_fraction=0,structural=True,min_worst_block_ssim=1)
            self.assertTrue(q["structural_passed"]);self.assertTrue(q["passed"]);self.assertTrue(q["worst_pixel_fraction_passed"])
            print("BOUNDED_PREVIEW frames=4 rendered=%d input_bytes=%d hits=1"%(reports[0]["rendered_frames"],reports[0]["motion_input_bytes"]))
