import tempfile,unittest,shutil
from video_engine.arm_ik3d import arm_motion_contract,pack_motion_contract,motion_speed_report,combine_bimanual_motion,insert_motion_holds,moving_shoulder_contract,mirror_arm_motion,unpack_motion_contract,reverse_arm_motion
from video_engine.storyboard import Shot,ShotTimeline,FrameTimeline
from video_engine.render_job_cache import inspect_scene_jobs_cache,iter_materialize_scene_jobs,plan_scene_jobs
from video_engine.blender_smoke import render_blender_motion_smoke
from video_engine.decoded_quality import compare_mp4,compare_timed_mp4,inspect_mp4,inspect_multi_region_motion,inspect_clip_seams,inspect_region_motion,_decode_rgb
from video_engine.frame_timing import _video_pts
@unittest.skipUnless(all(shutil.which(x) for x in ("blender","ffmpeg","ffprobe")),"Render tools unavailable")
class BoundedPreviewPipeline(unittest.TestCase):
    def test_bounded_preview(self):
        a=(.61,0,.95);b=(.61,-.7,1.65)
        motion=arm_motion_contract((.61,0,1.65),[a,b,a,b],(1,0,0),steps_per_segment=1,upper=.4,lower=.4,easing="linear")
        self.assertEqual(len(combine_bimanual_motion(motion,motion,max_contact_events=2)["contact_events"]),2)
        self.assertEqual(len(insert_motion_holds(motion,{0:1},max_frames=5)["poses"]),5)
        self.assertEqual(moving_shoulder_contract([(0,(0,0,0),(1,0,0)),(4,(1,0,0),(1,0,0))],(0,0,1),segment_easings=["ease_out"],max_frames=5)["poses"][2]["shoulder"][0],.75)
        single=pack_motion_contract(motion)
        self.assertEqual(reverse_arm_motion(reverse_arm_motion(single)),single)
        motion=combine_bimanual_motion(motion,unpack_motion_contract(mirror_arm_motion(single)))
        packed=pack_motion_contract(motion,max_frames=4)
        self.assertTrue(motion_speed_report(packed,max_idle_fraction=0,min_path_length=.1)["passed"])
        packed["pose_rows"]*=2;packed["secondary_rows"]*=2
        timeline=ShotTimeline([Shot("studio",8/24,camera="orbit")])
        self.assertEqual(next(timeline.iter_at([.1],max_queries=1))[0].name,"studio")
        idx=FrameTimeline(timeline)
        self.assertEqual(idx.summarize_render_jobs(0,4,include_shots=True,include_transitions=True)["transition_frames"],{"cut":4})
        self.assertEqual(len(list(idx.iter_span(0,4,shot_names=["studio"]))),4)
        self.assertEqual(list(idx.iter_transition_boundaries(0,4)),[])
        jobs=list(idx.iter_render_jobs(2,6,max_total_frames=4,camera_names=["orbit"],transition_names=["cut"],continuous_orbit=True))
        reports=[]
        def renderer(**kw):
            r=render_blender_motion_smoke(**kw,max_motion_input_bytes=2048,max_unique_geometries=4,max_unique_png_bytes=1000000,max_png_cache_bytes=64*64*3*2);reports.append(r);return r
        settings=dict(resolution=(64,64),samples=1,reuse_static_frames=False,reuse_repeated_frames=False,crf=28,encode_preset="veryfast",lighting="moonlight",render_threads=1,encode_threads=1,png_cache_frames=3,orbit_degrees=-90)
        self.assertEqual(plan_scene_jobs("1",jobs*2,packed,max_unique_jobs=1,**settings)["unique_jobs"],1)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(inspect_scene_jobs_cache(d,"1",jobs,packed,max_total_frames=4,**settings)["misses"],1)
            self.assertEqual(len(inspect_scene_jobs_cache(d,"1",jobs*2,packed,include_keys=True,max_unique_missing_jobs=1,**settings)["unique_missing_keys"]),1)
            r=list(iter_materialize_scene_jobs(d,"1",jobs,packed,max_total_frames=4,renderer=renderer,**settings))[0]
            self.assertEqual(inspect_scene_jobs_cache(d,"1",jobs,packed,max_total_frames=4,**settings)["hits"],1)
            self.assertTrue(all(x["cache_hit"] for x in iter_materialize_scene_jobs(d,"1",jobs*2,packed,reuse_verified_jobs=True,cache_only=True,**settings)))
            self.assertEqual(inspect_scene_jobs_cache(d,"1",jobs,packed,max_missing_jobs=0,**settings)["misses"],0)
            self.assertEqual(inspect_scene_jobs_cache(d,"1",jobs*2,packed,reuse_verified_keys=True,**settings)["verified_unique_hits"],1)
            q=compare_mp4(r["path"],_decode_rgb(r["path"],64,64),max_frames=4,pixel_error_threshold=0,max_error_pixel_fraction=0,max_worst_error_pixel_fraction=0,structural=True,min_worst_block_ssim=1,min_exact_frame_fraction=1,exact_prefilter=True)
            self.assertTrue(q["structural_passed"]);self.assertTrue(q["passed"]);self.assertTrue(q["worst_pixel_fraction_passed"])
            timed=compare_timed_mp4(r["path"],zip(_video_pts(r["path"]),_decode_rgb(r["path"],64,64)),max_failed_frame_fraction=0,min_frame_block_ssim=1,exact_prefilter=True)
            self.assertTrue(timed["passed"])
            self.assertEqual(inspect_mp4(r["path"],max_frames=4)["quality"]["frames"],4)
            self.assertIn(reports[0]["encoded"]["publication"],("hardlink","staged_copy"))
            self.assertEqual(reports[0]["orbit_degrees"],-90);self.assertEqual((reports[0]["orbit_frame_offset"],reports[0]["orbit_total_frames"]),(2,8));self.assertAlmostEqual(reports[0]["orbit_first_degrees"],-70-90*2/7);self.assertEqual(reports[0]["render_threads"],1);self.assertEqual(reports[0]["png_cache_frames"],2)
            self.assertTrue(inspect_region_motion(r["path"],(0,0,1,1),min_active_fraction=0)["active_fraction_passed"])
            self.assertTrue(inspect_clip_seams(r["path"],[1,2],region_px=(0,0,32,32),max_change=1)["passed"])
            regions=inspect_multi_region_motion(r["path"],{"all":(0,0,1,1),"same":(0,0,1,1)},min_active_fraction={"all":0})
            self.assertTrue(regions["all"]["active_fraction_passed"]);self.assertEqual(regions["all"]["mean_change"],regions["same"]["mean_change"])
            print("BOUNDED_PREVIEW frames=4 rendered=%d input_bytes=%d hits=1"%(reports[0]["rendered_frames"],reports[0]["motion_input_bytes"]))
