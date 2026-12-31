"""Cross-branch test: reusable story-job adapter and two moving arms."""
import shutil,tempfile,unittest
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene,Dialogue
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import timed_arm_motion_contract,combine_bimanual_motion
from video_engine.render_job_cache import materialize_scene_job
from video_engine.decoded_quality import validate_render_delivery,inspect_multi_region_motion

@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class BimanualSceneJob(unittest.TestCase):
    def test_both_arms_and_cache(self):
        c=build_frame_scene_contract(["Robot"],[Scene(Shot("Reach",6/24,camera="medium"),("Robot",),
            dialogue=(Dialogue("Robot","Ready",.04,.20),))])
        job=scene_render_jobs(c,max_frames_per_job=8)[0]
        a=timed_arm_motion_contract((.61,0,1.65),[(0,(.61,0,.9)),(5,(.05,-.4,1.35))],(1,0,0),upper=.4,lower=.4)
        b=timed_arm_motion_contract((-.61,0,1.65),[(0,(-.61,0,.9)),(5,(-.05,-.4,1.35))],(-1,0,0),upper=.4,lower=.4)
        motion=combine_bimanual_motion(a,b,contact_distance=.15)
        self.assertTrue(motion["contact_events"])
        self.assertTrue(job["dialogue_windows"])
        with tempfile.TemporaryDirectory() as d:
            first=materialize_scene_job(d,"3",job,motion,resolution=(160,96),samples=3,lighting="dramatic")
            again=materialize_scene_job(d,"3",job,motion,resolution=(160,96),samples=3,lighting="dramatic")
            self.assertFalse(first["cache_hit"]);self.assertTrue(again["cache_hit"])
            q=validate_render_delivery(first["path"],width=160,height=96,frames=6,fps=24)
            self.assertTrue(q["passed"],q["reasons"])
            r=inspect_multi_region_motion(first["path"],{"left":(0,0,.5,1),"right":(.5,0,1,1)})
            self.assertTrue(all(s["active_pairs"]>0 for s in r.values()),r)
            print("BIMANUAL",first["manifest"]["artifact"],"regions",r,"contacts",motion["contact_events"],"dialogue",job["dialogue_windows"])
