import tempfile,unittest,shutil
from pathlib import Path
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,unpack_motion_contract,mirror_arm_motion,pingpong_arm_motion,combine_bimanual_motion
from video_engine.storyboard import Shot
from video_engine.story_continuity import Scene
from video_engine.story_scene_contract import build_frame_scene_contract,scene_render_jobs,pack_scene_render_plan,recommend_orbit_frames,summarize_orbit_requirements,summarize_scene_render_budget
from video_engine.render_job_cache import plan_scene_jobs,iter_materialize_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke,plan_orbit_camera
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
        motion["pose_rows"]*=3;motion["secondary_rows"]*=3
        contract=build_frame_scene_contract(["A"],[Scene(Shot("orbit",frames/24,"orbit"),("A",))])
        self.assertTrue(summarize_orbit_requirements(contract,degrees,limit,easing="smooth")["passed"])
        repeated=pingpong_arm_motion(pack_motion_contract(primary),cycles=2,max_frames=16)
        self.assertEqual(len(repeated["pose_rows"]),16)
        budget=summarize_scene_render_budget(contract,max_frames_per_job=4,resolution=(64,64),max_raw_rgb_bytes=98304,samples=1,max_pixel_samples=32768)
        self.assertEqual((budget["jobs"],budget["raw_rgb_bytes"],budget["pixel_samples"],budget["passed"]),(2,98304,32768,True))
        jobs=scene_render_jobs(contract,max_frames_per_job=4,continuous_orbit=True)
        plan=pack_scene_render_plan(jobs,indexed=True)
        settings=dict(resolution=(64,64),samples=1,render_threads=1,encode_threads=1,orbit_degrees=degrees,orbit_easing="smooth",max_orbit_step_degrees=limit,lighting="moonlight",crf=28,encode_preset="veryfast",max_raw_rgb_bytes=49152,max_png_cache_bytes=24576,max_pixel_samples=16384)
        reports=[]
        def renderer(**kw):
            result=render_blender_motion_smoke(**kw);reports.append(result);return result
        self.assertEqual(plan_scene_jobs("77",plan,motion,**settings)["unique_jobs"],2)
        with tempfile.TemporaryDirectory() as d:
            results=list(iter_materialize_scene_jobs(d,"77",plan,motion,renderer=renderer,reuse_verified_jobs=True,max_cache_misses=2,**settings))
            self.assertEqual([r["orbit_frame_offset"] for r in reports],[0,4])
            self.assertTrue(all(r["pixel_samples"]==16384 and r["raw_rgb_total_bytes"]==49152 and r["png_cache_capacity_bytes"]==24576 for r in reports))
            self.assertTrue(all(r["orbit_step_bound_degrees"]<=limit for r in reports))
            plan_camera=plan_orbit_camera(frames=4,orbit_total_frames=8,orbit_degrees=degrees,orbit_easing="smooth",max_orbit_step_degrees=limit)
            self.assertAlmostEqual(reports[0]["orbit_peak_step_degrees"],plan_camera["peak_step_degrees"])
            compatible={**settings,"max_orbit_step_degrees":25,"max_raw_rgb_bytes":60000,"max_pixel_samples":20000}
            cached=list(iter_materialize_scene_jobs(d,"77",plan,motion,cache_only=True,reuse_verified_jobs=True,**compatible))
            self.assertTrue(all(r["cache_hit"] for r in cached));self.assertEqual(len(reports),2)
            output=Path(d)/"assembly.mp4"
            assembly=assemble_verified_clips([(r["path"],r["manifest"]["artifact"],4) for r in results],output,fps=24,width=64,height=64)
            self.assertEqual(assembly["frames"],frames)
            seam=inspect_clip_seams(output,[4],stop_after_last_boundary=True,exact_prefilter=True,include_summary=True,context_pairs=1,max_context_ratio=2,max_decoded_rgb_bytes=73728)
            self.assertEqual(seam["decoded_rgb_bytes"],73728);self.assertEqual(seam["frames_examined"],6);self.assertEqual(seam["seams"][0]["context_pairs"],2)
            print("ORBIT_STEP_QUALITY frames=%d seam=%.6f default_pass=%s step_bound=%.6f context_ratio=%.4f second_render_count=0 packed_frames=24 rendered_frames=8"%(frames,seam["summary"]["worst_change"],seam["passed"],reports[0]["orbit_step_bound_degrees"],seam["seams"][0]["context_ratio"]))
            self.assertTrue(seam["passed"],seam)
