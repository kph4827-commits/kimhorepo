import shutil,tempfile,unittest
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.render_job_cache import materialize_scene_job
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import compare_timed_mp4,_decode_rgb
from video_engine.frame_timing import _video_pts
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class PresetPipeline(unittest.TestCase):
    def test_packed_render_and_cache(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,a,b,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        packed=pack_motion_contract(motion)
        self.assertEqual(motion_speed_report(packed),motion_speed_report(motion))
        shot=Shot("studio",4/24,camera="medium")
        self.assertEqual([i for _,i,_ in FrameTimeline(ShotTimeline([shot])).iter_span(0,4,step=2)],[0,2])
        job=scene_render_jobs(build_frame_scene_contract(["A"],[Scene(shot,("A",))]))[0]
        reports=[]
        def renderer(**kwargs):
            r=render_blender_motion_smoke(**kwargs);reports.append(r);return r
        settings=dict(resolution=(64,64),samples=1,lighting="studio",reuse_static_frames=True,reuse_repeated_frames=True,max_rendered_frames=2,crf=28,encode_preset="veryfast")
        with tempfile.TemporaryDirectory() as d:
            r=materialize_scene_job(d,"1",job,packed,renderer=renderer,**settings)
            hit=materialize_scene_job(d,"1",job,packed,cache_only=True,**settings)
            self.assertTrue(hit["cache_hit"]);self.assertEqual(reports[0]["encoded"]["preset"],"veryfast")
            self.assertEqual(reports[0]["rendered_frames"],2)
            q=compare_timed_mp4(r["path"],zip(_video_pts(r["path"]),_decode_rgb(r["path"],64,64)),max_frames=4,max_mean_timing_error_ms=0,max_mean_mae=0)
            self.assertTrue(q["passed"]);self.assertEqual(q["frames"],4)
            print("PRESET_PIPELINE frames=4 rendered=2 preset=veryfast cache_hit=True mean_timing_error_ms=0")
