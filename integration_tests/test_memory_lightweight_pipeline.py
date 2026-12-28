"""Cross-branch smoke: disk reuse, streaming batch and shared RGB differences."""
import shutil,tempfile,unittest
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import moving_shoulder_contract,insert_motion_holds
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.render_job_cache import materialize_scene_jobs
from video_engine.decoded_quality import validate_render_delivery,compare_mp4,_decode_rgb

@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class MemoryLightweightPipeline(unittest.TestCase):
    def test_linked_pngs(self):
        motion=moving_shoulder_contract([(0,(.61,0,1.65),(0,0,-.7)),(3,(.7,0,1.7),(0,-.7,0))],(1,0,0),upper=.4,lower=.4)
        motion=insert_motion_holds(motion,{1:3})
        c=build_frame_scene_contract(["Robot"],[Scene(Shot("Hold",7/24),("Robot",))])
        plan=pack_scene_render_plan(scene_render_jobs(c,max_frames_per_job=8),indexed=True)
        reports=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw);reports.append(r);return r
        with tempfile.TemporaryDirectory() as d:
            result=materialize_scene_jobs(d,"7",plan,motion,resolution=(160,96),samples=3,reuse_static_frames=True,renderer=renderer)[0]
            q=validate_render_delivery(result["path"],width=160,height=96,frames=7,fps=24,hold_ranges=motion["hold_ranges"],regions={"all":(0,0,1,1)})
            self.assertTrue(q["passed"],q["reasons"])
            r=reports[0];self.assertEqual(r["rendered_frames"],4)
            self.assertEqual(r["reused_frames"],3)
            self.assertLessEqual(r["unique_png_bytes"],r["total_bytes"])
            self.assertEqual(r["validated_png_decodes"],r["unique_png_files"])
            ref=list(_decode_rgb(result["path"],160,96))
            comp=compare_mp4(result["path"],ref)
            self.assertTrue(comp["exact"])
            hit=materialize_scene_jobs(d,"7",plan,motion,resolution=(160,96),samples=3,reuse_static_frames=True,renderer=renderer)[0]
            self.assertTrue(hit["cache_hit"]);self.assertEqual(len(reports),1)
            print("PNG_DECODES",r["validated_png_decodes"],"OF",r["frames"],"EXACT",comp["exact"],"CACHE_HIT",hit["cache_hit"])
            print("LINKED_PNG",r["total_bytes"],r["unique_png_bytes"],r["unique_png_files"],"HOLD",q["inspection"]["holds"])
