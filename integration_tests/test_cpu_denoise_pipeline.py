import shutil,tempfile,unittest
from video_engine.arm_ik3d import arm_motion_contract
from video_engine.storyboard import Shot,ShotTimeline
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.render_job_cache import materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import inspect_mp4
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class CPUDenoisePipeline(unittest.TestCase):
    def test_filtered_repeated_pose_and_frame_index(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,b,a,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="smoother")
        shot=Shot("filtered",4/24,camera="medium")
        self.assertEqual(ShotTimeline([shot]).frame_index().at(3),(shot,3))
        jobs=scene_render_jobs(build_frame_scene_contract(["A"],[Scene(shot,("A",))]))
        reports=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw);reports.append(r);return r
        with tempfile.TemporaryDirectory() as d:
            opts=dict(resolution=(64,64),samples=2,denoise=True,lighting="studio",reuse_static_frames=True,reuse_repeated_frames=True,max_rendered_frames=2)
            r=materialize_scene_jobs(d,"1",jobs,motion,renderer=renderer,**opts)[0]
            self.assertEqual(reports[0]["denoised_unique_frames"],2)
            self.assertEqual(reports[0]["reused_frames"],2)
            self.assertTrue(materialize_scene_jobs(d,"1",jobs,motion,cache_only=True,**opts)[0]["cache_hit"])
            quality=inspect_mp4(r["path"],expected_fps=24,luminance=True,regions={"all":(0,0,1,1)})
            self.assertTrue(quality["timing"]["passed"]);self.assertEqual(quality["quality"]["frames"],4)
            print("CPU_MEDIAN",reports[0]["denoised_unique_frames"],"REUSED",reports[0]["reused_frames"],"FRAMES",quality["quality"]["frames"])
