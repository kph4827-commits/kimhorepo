"""Run with merged/overlay render, action, quality, recovery and story modules."""
import shutil,tempfile,unittest
from pathlib import Path
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import arm_motion_contract
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import validate_render_delivery
from video_engine.stage_artifact import build_stage_cache_manifest,verify_stage_cache

@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class CrossBranchPipeline(unittest.TestCase):
    def test_scene_to_verified_video(self):
        scene=build_frame_scene_contract(["Robot"],[Scene(Shot("Reach",8/24),("Robot",))])
        job=scene_render_jobs(scene,max_frames_per_job=24)[0]
        motion=arm_motion_contract((.61,0,1.65),[(.61,0,.9),(.61,-.7,1.65)],
             (1,0,0),fps=job["fps"],steps_per_segment=job["frames"]-1,upper=.4,lower=.4)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"render.mp4"
            r=render_blender_motion_smoke(frames=job["frames"],fps=job["fps"],encode=True,motion=motion,output_path=p)
            q=validate_render_delivery(p,width=96,height=96,frames=job["frames"],fps=job["fps"])
            self.assertTrue(q["passed"],q["reasons"])
            m=build_stage_cache_manifest(p,"render","1",{"job":job,"motion":motion})
            self.assertTrue(verify_stage_cache(p,m,"render","1",{"job":job,"motion":motion}))
            self.assertFalse(verify_stage_cache(p,m,"render","2",{"job":job,"motion":motion}))
            print("INTEGRATED",r["encoded"],"cadence",q["inspection"]["timing"],"dark",q["inspection"]["luminance"]["dark_frames"])
