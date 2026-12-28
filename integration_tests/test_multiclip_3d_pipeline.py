"""Cross-branch overlay test: two render jobs assembled into one verified video."""
import shutil,tempfile,unittest
from pathlib import Path
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import timed_arm_motion_contract
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import validate_render_delivery,inspect_clip_seams
from video_engine.clip_assembly import assemble_verified_clips
from video_engine.stage_artifact import fingerprint_stage_artifact

@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class MulticlipPipeline(unittest.TestCase):
    def test_multi_job_delivery(self):
        c=build_frame_scene_contract(["Robot"],[Scene(Shot("Reach",16/24),("Robot",))])
        jobs=scene_render_jobs(c,max_frames_per_job=8,min_frames_per_job=2)
        motion=timed_arm_motion_contract((.61,0,1.65),[(0,(.61,0,.9)),(6,(.61,-.5,1.3)),(15,(.61,-.7,1.65))],
              (1,0,0),fps=24,upper=.4,lower=.4)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);clips=[]
            for i,job in enumerate(jobs):
                p=root/f"clip{i}.mp4"
                model={**motion,"poses":motion["poses"][job["start_frame"]:job["end_frame_exclusive"]]}
                render_blender_motion_smoke(frames=job["frames"],fps=24,encode=True,motion=model,output_path=p,resolution=(160,96),samples=3)
                clips.append((p,fingerprint_stage_artifact(p),job["frames"]))
            out=root/"assembled.mp4"
            r=assemble_verified_clips(clips,out,fps=24,width=160,height=96)
            q=validate_render_delivery(out,width=160,height=96,frames=16,fps=24)
            seam=inspect_clip_seams(out,[8])
            self.assertTrue(q["passed"],q["reasons"])
            self.assertTrue(seam["passed"],seam)
            self.assertEqual(r["frames"],16)
            print("MULTICLIP",r,"SEAM",seam,"CADENCE",q["inspection"]["timing"],"DARK",q["inspection"]["luminance"]["dark_frames"])
