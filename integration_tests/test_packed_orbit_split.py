import tempfile,unittest,shutil
from pathlib import Path
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,unpack_motion_contract,mirror_arm_motion,reverse_arm_motion,combine_bimanual_motion
from video_engine.storyboard import Shot
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan
from video_engine.render_job_cache import plan_scene_jobs,iter_materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.clip_assembly import assemble_verified_clips
from video_engine.decoded_quality import inspect_clip_seams
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class PackedOrbitSplit(unittest.TestCase):
    def test_split_smooth_orbit(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        primary=arm_motion_contract((.61,0,1.65),[a,b,a,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        single=pack_motion_contract(primary)
        fused=mirror_arm_motion(single,reverse=True)
        self.assertEqual(fused,reverse_arm_motion(mirror_arm_motion(single)))
        motion=pack_motion_contract(combine_bimanual_motion(primary,unpack_motion_contract(fused)))
        contract=build_frame_scene_contract(["A"],[Scene(Shot("orbit",4/24,"orbit"),("A",))])
        jobs=scene_render_jobs(contract,max_frames_per_job=2,continuous_orbit=True)
        plan=pack_scene_render_plan(jobs,indexed=True)
        settings=dict(resolution=(64,64),samples=1,render_threads=1,encode_threads=1,orbit_degrees=-90,orbit_easing="smooth",lighting="moonlight",crf=28,encode_preset="veryfast")
        reports=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw);reports.append(r);return r
        self.assertEqual(plan_scene_jobs("73",plan,motion,**settings)["unique_jobs"],2)
        with tempfile.TemporaryDirectory() as d:
            results=list(iter_materialize_scene_jobs(d,"73",plan,motion,renderer=renderer,reuse_verified_jobs=True,max_cache_misses=2,**settings))
            self.assertEqual(len(reports),2)
            self.assertEqual([r["orbit_frame_offset"] for r in reports],[0,2])
            self.assertTrue(all(r["orbit_total_frames"]==4 and r["orbit_easing"]=="smooth" for r in reports))
            t=1/3
            self.assertAlmostEqual(reports[0]["orbit_last_degrees"],-70-90*t*t*(3-2*t))
            self.assertAlmostEqual(reports[1]["orbit_last_degrees"],-160)
            self.assertLess(reports[1]["orbit_first_degrees"],reports[0]["orbit_last_degrees"])
            output=Path(d)/"assembled.mp4"
            assembled=assemble_verified_clips([(r["path"],r["manifest"]["artifact"],2) for r in results],output,fps=24,width=64,height=64)
            self.assertEqual(assembled["frames"],4)
            seam=inspect_clip_seams(output,[2],max_change=1,stop_after_last_boundary=True)
            self.assertEqual(seam["frames_examined"],3);self.assertFalse(seam["complete_scan"])
            self.assertTrue(seam["passed"])
            print("PACKED_ORBIT_SPLIT clips=2 frames=4 seam_change=%.6f prefix_frames=%d angles=%.2f..%.2f -> %.2f..%.2f"%(seam["seams"][0]["change"],seam["frames_examined"],reports[0]["orbit_first_degrees"],reports[0]["orbit_last_degrees"],reports[1]["orbit_first_degrees"],reports[1]["orbit_last_degrees"]))
