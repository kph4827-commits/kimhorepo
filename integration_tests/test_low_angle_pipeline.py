"""Exercise the new low-angle contract, render policy and exact-image gate."""
import shutil,tempfile,unittest
from video_engine.arm_ik3d import arm_motion_contract
from video_engine.storyboard import Shot
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan,unpack_scene_render_plan
from video_engine.render_job_cache import materialize_scene_job
from video_engine.decoded_quality import compare_mp4,_decode_rgb
from video_engine.structural_quality import source_quality_gate
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class LowAnglePipeline(unittest.TestCase):
    def test_low_angle_cached_motion(self):
        motion=arm_motion_contract((.61,0,1.65),[(.61,0,.95),(.61,-.7,1.65)],(1,0,0),steps_per_segment=1,upper=.4,lower=.4)
        plan=build_frame_scene_contract(["Robot"],[Scene(Shot("low",2/24,camera="low_angle"),("Robot",))])
        jobs=unpack_scene_render_plan(pack_scene_render_plan(scene_render_jobs(plan),indexed=True),max_jobs=1)
        with tempfile.TemporaryDirectory() as d:
            settings=dict(resolution=(64,64),samples=1,min_motion_change=.0001)
            a=materialize_scene_job(d,"1",jobs[0],motion,**settings)
            b=materialize_scene_job(d,"1",jobs[0],motion,**settings)
            self.assertFalse(a["cache_hit"]);self.assertTrue(b["cache_hit"])
            quality=compare_mp4(b["path"],_decode_rgb(a["path"],64,64),structural=True,max_frames=2)
            self.assertEqual(quality["frames"],2)
            self.assertTrue(quality["exact"]);self.assertEqual(quality["block_luma_ssim"],1.)
            self.assertTrue(source_quality_gate(quality,min_psnr_db=40)["passed"])
            print("LOW_ANGLE",jobs[0]["camera"],"CACHE_HIT",b["cache_hit"],"SSIM",quality["block_luma_ssim"])
