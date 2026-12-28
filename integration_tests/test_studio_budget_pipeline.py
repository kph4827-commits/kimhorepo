import shutil,tempfile,unittest
from video_engine.arm_ik3d import arm_motion_contract
from video_engine.storyboard import Shot,ShotTimeline
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.render_job_cache import iter_materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import inspect_mp4
from video_engine.temporal_quality import temporal_gate
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class StudioBudgetPipeline(unittest.TestCase):
    def test_studio_repeated_pose_budget(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,b,a,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        shot=Shot("studio",4/24,camera="medium")
        self.assertEqual(len(list(ShotTimeline([shot]).iter_frames(max_frames=4))),4)
        jobs=scene_render_jobs(build_frame_scene_contract(["A"],[Scene(shot,("A",))]))
        reports=[]
        def renderer(**kwargs):
            r=render_blender_motion_smoke(**kwargs);reports.append(r);return r
        with tempfile.TemporaryDirectory() as d:
            r=list(iter_materialize_scene_jobs(d,"1",jobs,motion,renderer=renderer,resolution=(64,64),samples=1,lighting="studio",reuse_static_frames=True,reuse_repeated_frames=True,max_rendered_frames=2,max_total_frames=4))[0]
            self.assertEqual((reports[0]["rendered_frames"],reports[0]["reused_frames"]),(2,2))
            result=inspect_mp4(r["path"],luminance=True,expected_fps=24)
            self.assertEqual(result["quality"]["frames"],4)
            self.assertTrue(result["timing"]["passed"])
            self.assertTrue(temporal_gate(result["quality"],max_mean_noncut_change=1,max_cut_fraction=1)["passed"])
            print("STUDIO_RENDER",reports[0]["rendered_frames"],"REUSED",reports[0]["reused_frames"],"FRAMES",result["quality"]["frames"])
