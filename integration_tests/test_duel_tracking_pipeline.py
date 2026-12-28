import shutil,tempfile,unittest
from video_engine.arm_ik3d import arm_motion_contract,combine_bimanual_motion
from video_engine.storyboard import Shot,ShotTimeline
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.render_job_cache import materialize_scene_jobs
from video_engine.decoded_quality import inspect_clip_seams
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class DuelTrackingPipeline(unittest.TestCase):
    def test_bimanual_story_render_and_seam(self):
        a=arm_motion_contract((.61,0,1.65),[(.61,0,.95),(.61,-.7,1.65)],(1,0,0),steps_per_segment=1,upper=.4,lower=.4)
        b=arm_motion_contract((-.61,0,1.65),[(-.61,0,.95),(-.61,-.7,1.65)],(-1,0,0),steps_per_segment=1,upper=.4,lower=.4)
        motion=combine_bimanual_motion(a,b,min_approach_speed=.1)
        shot=Shot("duel",2/24,camera="duel_tracking")
        self.assertEqual(ShotTimeline([shot]).at(1/24)[0],shot)
        plan=build_frame_scene_contract(["A","B"],[Scene(shot,("A","B"))])
        jobs=scene_render_jobs(plan)
        with tempfile.TemporaryDirectory() as d:
            clips=materialize_scene_jobs(d,"1",jobs,motion,max_jobs=1,max_total_frames=2,resolution=(64,64),samples=1)
            r=inspect_clip_seams(clips[0]["path"],[1],max_change=1,max_frames=2)
            self.assertEqual(r["frames"],2);self.assertGreater(r["seams"][0]["change"],0)
            self.assertTrue(r["passed"]);print("DUEL_TRACKING",r)
