"""Cross-branch test: story camera, moving shoulder, lighting, cache and quality."""
import shutil,tempfile,time,unittest
from pathlib import Path
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.story_continuity import Scene
from video_engine.storyboard import Shot
from video_engine.arm_ik3d import moving_shoulder_contract
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import validate_render_delivery,inspect_region_motion
from video_engine.render_job_cache import materialize_render_job

@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class CachedDirectedRender(unittest.TestCase):
    def test_directed_cached_video(self):
        c=build_frame_scene_contract(["Robot"],[Scene(Shot("Reach",6/24,camera="tracking"),("Robot",))])
        job=scene_render_jobs(c,max_frames_per_job=8)[0]
        motion=moving_shoulder_contract([(0,(.61,0,1.65),(0,0,-.7)),(5,(.7,0,1.7),(0,-.7,0))],(1,0,0),upper=.4,lower=.4)
        settings={"job":job,"motion":motion,"resolution":[160,96],"lighting":"dramatic","samples":3}
        calls=[]
        def render(p):
            calls.append(p)
            return render_blender_motion_smoke(frames=job["frames"],fps=job["fps"],encode=True,
                motion=motion,output_path=p,resolution=(160,96),samples=3,camera=job["camera"],lighting="dramatic")
        with tempfile.TemporaryDirectory() as d:
            start=time.perf_counter();a=materialize_render_job(d,"2",settings,render);miss=time.perf_counter()-start
            start=time.perf_counter();b=materialize_render_job(d,"2",settings,render);hit=time.perf_counter()-start
            self.assertFalse(a["cache_hit"]);self.assertTrue(b["cache_hit"]);self.assertEqual(len(calls),1)
            self.assertEqual(a["manifest"],b["manifest"])
            q=validate_render_delivery(b["path"],width=160,height=96,frames=6,fps=24)
            region=inspect_region_motion(b["path"],(.2,.1,.9,.9))
            self.assertTrue(q["passed"],q["reasons"])
            self.assertGreater(region["active_pairs"],0)
            print("CACHE_RENDER",a["manifest"]["artifact"],"miss_seconds",miss,"hit_seconds",hit,"region",region)
