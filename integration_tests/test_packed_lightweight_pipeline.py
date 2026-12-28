"""Cross-branch: lossless compact transport and PNG compression A/B."""
import json,shutil,tempfile,time,unittest
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import timed_arm_motion_contract,pack_motion_contract
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.render_job_cache import materialize_scene_jobs
from video_engine.decoded_quality import validate_render_delivery,compare_mp4,_decode_rgb

@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class PackedPipeline(unittest.TestCase):
    def test_packed_transport_and_png_equivalence(self):
        c=build_frame_scene_contract(["Robot"],[Scene(Shot("Reach",4/24),("Robot",))])
        jobs=scene_render_jobs(c,max_frames_per_job=8)
        motion=timed_arm_motion_contract((.61,0,1.65),[(0,(.61,0,.9)),(3,(.61,-.7,1.65))],(1,0,0),upper=.4,lower=.4)
        reports=[];times=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw);reports.append(r);return r
        with tempfile.TemporaryDirectory() as d:
            start=time.perf_counter()
            baseline=materialize_scene_jobs(d,"5",jobs,motion,resolution=(160,96),samples=3,png_compression=15,renderer=renderer)[0]
            times.append(time.perf_counter()-start)
            start=time.perf_counter()
            optimized=materialize_scene_jobs(d,"5",pack_scene_render_plan(jobs),pack_motion_contract(motion),resolution=(160,96),samples=3,png_compression=60,renderer=renderer)[0]
            times.append(time.perf_counter()-start)
            again=materialize_scene_jobs(d,"5",jobs,motion,resolution=(160,96),samples=3,png_compression=60,renderer=renderer)[0]
            self.assertTrue(again["cache_hit"]);self.assertEqual(len(reports),2)
            q=validate_render_delivery(optimized["path"],width=160,height=96,frames=4,fps=24,regions={"left":(0,0,.5,1),"right":(.5,0,1,1)})
            self.assertTrue(q["passed"],q["reasons"])
            cmp=compare_mp4(optimized["path"],list(_decode_rgb(baseline["path"],160,96)))
            self.assertTrue(cmp["exact"],cmp)
            print("PNG_AB",[(r["total_bytes"],r["encoded"]["bytes"]) for r in reports],"seconds",times,"MAE",cmp["mae"])
        # Representative larger metadata sample, not a rendered long scene.
        long=build_frame_scene_contract(["Robot","Partner"],[Scene(Shot("Long",10),("Robot","Partner"))])
        plan=scene_render_jobs(long,max_frames_per_job=8)
        trajectory=timed_arm_motion_contract((.61,0,1.65),[(0,(.61,0,.9)),(239,(.61,-.7,1.65))],(1,0,0),upper=.4,lower=.4)
        size=lambda x:len(json.dumps(x,separators=(",",":")).encode())
        print("TRANSPORT",size(trajectory),size(pack_motion_contract(trajectory)),size(plan),size(pack_scene_render_plan(plan)))
