import shutil,tempfile,unittest
from video_engine.arm_ik3d import timed_arm_motion_contract
from video_engine.storyboard import Shot,ShotTimeline
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs
from video_engine.render_job_cache import materialize_scene_jobs
from video_engine.decoded_quality import compare_timed_mp4,_decode_rgb
from video_engine.frame_timing import _video_pts
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class HighAngleCacheOnlyPipeline(unittest.TestCase):
    def test_linear_high_angle_cache_hit_and_timed_quality(self):
        motion=timed_arm_motion_contract((.61,0,1.65),[(0,(.61,0,.95)),(3,(.61,-.7,1.65))],(1,0,0),upper=.4,lower=.4,easing="linear")
        shot=Shot("high",4/24,camera="high_angle")
        self.assertEqual([s for s,_ in ShotTimeline([shot]).iter_at([0,1/24])],[shot,shot])
        jobs=scene_render_jobs(build_frame_scene_contract(["A"],[Scene(shot,("A",))]))
        with tempfile.TemporaryDirectory() as d:
            options=dict(resolution=(64,64),samples=1,max_total_frames=4)
            first=materialize_scene_jobs(d,"1",jobs,motion,**options)[0]
            hit=materialize_scene_jobs(d,"1",jobs,motion,cache_only=True,**options)[0]
            self.assertTrue(hit["cache_hit"])
            p=first["path"]
            reference=zip(_video_pts(p),_decode_rgb(p,64,64))
            quality=compare_timed_mp4(hit["path"],reference,max_frames=4,max_mean_mae=0,max_frame_mae=0)
            self.assertTrue(quality["passed"]);self.assertEqual(quality["frames"],4)
            print("HIGH_ANGLE_CACHED",hit["cache_hit"],"MEAN_MAE",quality["mean_mae"])
