import tempfile,unittest,shutil
from pathlib import Path
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,unpack_motion_contract,mirror_arm_motion,pingpong_arm_motion,combine_bimanual_motion
from video_engine.storyboard import Shot
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan,recommend_orbit_frames
from video_engine.render_job_cache import plan_scene_jobs,iter_materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.clip_assembly import assemble_verified_clips
from video_engine.decoded_quality import inspect_clip_seams
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class OrbitStepQuality(unittest.TestCase):
    def test_bounded_smooth_orbit(self):
        degrees=-90;limit=20
        frames=recommend_orbit_frames(degrees,limit,easing="smooth");self.assertEqual(frames,8)
        a=(.61,0,.95);b=(.61,-.7,1.65)
        primary=arm_motion_contract((.61,0,1.65),[a,b],(1,0,0),steps_per_segment=4,upper=.4,lower=.4,easing="smooth")
        loop=pingpong_arm_motion(pack_motion_contract(primary),max_frames=frames)
        motion=pack_motion_contract(combine_bimanual_motion(unpack_motion_contract(loop),unpack_motion_contract(mirror_arm_motion(loop))))
        contract=build_frame_scene_contract(["A"],[Scene(Shot("orbit",frames/24,"orbit"),("A",))])
        jobs=scene_render_jobs(contract,max_frames_per_job=4,continuous_orbit=True)
        plan=pack_scene_render_plan(jobs,indexed=True)
        settings=dict(resolution=(64,64),samples=1,render_threads=1,encode_threads=1,orbit_degrees=degrees,orbit_easing="smooth",max_orbit_step_degrees=limit,lighting="moonlight",crf=28,encode_preset="veryfast")
        reports=[]
        def renderer(**kw):
            result=render_blender_motion_smoke(**kw);reports.append(result);return result
        self.assertEqual(plan_scene_jobs("74",plan,motion,**settings)["unique_jobs"],2)
        with tempfile.TemporaryDirectory() as d:
            results=list(iter_materialize_scene_jobs(d,"74",plan,motion,renderer=renderer,reuse_verified_jobs=True,max_cache_misses=2,**settings))
            self.assertEqual([r["orbit_frame_offset"] for r in reports],[0,4])
            self.assertTrue(all(r["orbit_step_bound_degrees"]<=limit for r in reports))
            output=Path(d)/"assembly.mp4"
            assembly=assemble_verified_clips([(r["path"],r["manifest"]["artifact"],4) for r in results],output,fps=24,width=64,height=64)
            self.assertEqual(assembly["frames"],frames)
            seam=inspect_clip_seams(output,[4],stop_after_last_boundary=True,exact_prefilter=True,include_summary=True)
            self.assertEqual(seam["frames_examined"],5)
            print("ORBIT_STEP_QUALITY frames=%d seam=%.6f default_pass=%s step_bound=%.6f"%(frames,seam["summary"]["worst_change"],seam["passed"],reports[0]["orbit_step_bound_degrees"]))
            self.assertTrue(seam["passed"],seam)
