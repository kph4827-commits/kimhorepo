"""Cross-branch measured A/B test for persistent render and fused quality."""
import shutil,tempfile,time,unittest
from pathlib import Path
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import timed_arm_motion_contract
from video_engine.render_job_cache import materialize_scene_jobs
from video_engine.decoded_quality import validate_render_delivery,compare_mp4,_decode_rgb

@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class LightweightPipeline(unittest.TestCase):
    def test_persistent_render_equivalent(self):
        scene=build_frame_scene_contract(["Robot"],[Scene(Shot("Reach",4/24),("Robot",))])
        jobs=scene_render_jobs(scene,max_frames_per_job=8)
        motion=timed_arm_motion_contract((.61,0,1.65),[(0,(.61,0,.9)),(3,(.61,-.7,1.65))],(1,0,0),upper=.4,lower=.4)
        regions={"left":(0,0,.5,1),"right":(.5,0,1,1)}
        with tempfile.TemporaryDirectory() as d:
            times=[];paths=[]
            for enabled in (False,True):
                start=time.perf_counter()
                result=materialize_scene_jobs(d,"4",jobs,motion,resolution=(160,96),samples=3,persistent_data=enabled)[0]
                times.append(time.perf_counter()-start);paths.append(result["path"])
            quality=validate_render_delivery(paths[1],width=160,height=96,frames=4,fps=24,regions=regions)
            self.assertTrue(quality["passed"],quality["reasons"])
            self.assertEqual(len(quality["inspection"]["regions"]),2)
            with_frames=list(_decode_rgb(paths[0],160,96))
            comparison=compare_mp4(paths[1],with_frames)
            self.assertLess(comparison["mae"],1.)
            print("RENDER_AB",times,"COMPARE",comparison,"REGIONS",quality["inspection"]["regions"])
