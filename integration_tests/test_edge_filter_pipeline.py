import shutil,tempfile,unittest
from video_engine.arm_ik3d import arm_motion_contract,motion_speed_report
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.render_job_cache import materialize_scene_job
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import compare_mp4,_decode_rgb
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class EdgePipeline(unittest.TestCase):
    def test_render_and_cache(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,b,a,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        self.assertGreater(motion_speed_report(motion)["hands"]["primary"]["peak_speed"],0)
        shot=Shot("studio",4/24,camera="medium")
        self.assertEqual(len(list(FrameTimeline(ShotTimeline([shot])).iter_span(1,4))),3)
        job=scene_render_jobs(build_frame_scene_contract(["A"],[Scene(shot,("A",))]))[0]
        reports=[]
        def renderer(**kwargs):
            r=render_blender_motion_smoke(**kwargs);reports.append(r);return r
        settings=dict(resolution=(64,64),samples=1,lighting="studio",reuse_static_frames=True,reuse_repeated_frames=True,max_rendered_frames=2,denoise=True,denoise_edge_threshold=32)
        with tempfile.TemporaryDirectory() as d:
            r=materialize_scene_job(d,"1",job,motion,renderer=renderer,**settings)
            hit=materialize_scene_job(d,"1",job,motion,cache_only=True,**settings)
            self.assertTrue(hit["cache_hit"]);self.assertEqual(reports[0]["denoised_unique_frames"],2)
            q=compare_mp4(r["path"],_decode_rgb(r["path"],64,64),max_frames=4,max_mean_mae=0)
            self.assertTrue(q["passed"]);self.assertEqual(q["frames"],4)
            print("EDGE_PIPELINE unique=2 reuse=2 cache_hit=True exact_decode=True")
