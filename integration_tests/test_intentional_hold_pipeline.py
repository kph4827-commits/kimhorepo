"""Cross-branch A/B: authored hold, render reuse, indexed plan and hold gate."""
import json,shutil,tempfile,time,unittest
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import timed_arm_motion_contract,insert_motion_holds
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.render_job_cache import materialize_scene_jobs
from video_engine.decoded_quality import validate_render_delivery,compare_mp4,_decode_rgb

@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class IntentionalHoldPipeline(unittest.TestCase):
    def test_hold_reuses_frames(self):
        motion=timed_arm_motion_contract((.61,0,1.65),[(0,(.61,0,.9)),(3,(.61,-.7,1.65))],(1,0,0),upper=.4,lower=.4)
        motion=insert_motion_holds(motion,{1:3})
        c=build_frame_scene_contract(["Robot"],[Scene(Shot("Hold",7/24),("Robot",))])
        jobs=scene_render_jobs(c,max_frames_per_job=8)
        reports=[];times=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw);reports.append(r);return r
        with tempfile.TemporaryDirectory() as d:
            paths=[]
            for reuse in (False,True):
                start=time.perf_counter()
                r=materialize_scene_jobs(d,"6",pack_scene_render_plan(jobs,indexed=True),motion,resolution=(160,96),samples=3,reuse_static_frames=reuse,renderer=renderer)[0]
                times.append(time.perf_counter()-start);paths.append(r["path"])
            comparison=compare_mp4(paths[1],list(_decode_rgb(paths[0],160,96)))
            self.assertTrue(comparison["exact"],comparison)
            q=validate_render_delivery(paths[1],width=160,height=96,frames=7,fps=24,hold_ranges=motion["hold_ranges"])
            self.assertTrue(q["passed"],q["reasons"])
            self.assertEqual([x["rendered_frames"] for x in reports],[7,4])
            print("HOLD_AB","seconds",times,"renders",[r["rendered_frames"] for r in reports],"MAE",comparison["mae"],"gate",q["inspection"]["holds"])
        long=build_frame_scene_contract(["A","B"],[Scene(Shot("Long",10),("A","B"))])
        j=scene_render_jobs(long,max_frames_per_job=8)
        size=lambda p:len(json.dumps(p,separators=(",",":")).encode())
        print("INDEXED_PLAN",size(pack_scene_render_plan(j)),size(pack_scene_render_plan(j,indexed=True)))
