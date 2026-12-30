import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine import decoded_quality as q
class ContextGate(unittest.TestCase):
    def test_ratio_gate_and_absolute(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (0,1,15,16)]
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)):
            self.assertTrue(q.inspect_clip_seams("x",[2],context_pairs=1)["passed"])
            r=q.inspect_clip_seams("x",[2],context_pairs=1,max_context_ratio=2)
            self.assertFalse(r["passed"]);self.assertAlmostEqual(r["seams"][0]["context_ratio"],14)
            self.assertFalse(q.inspect_clip_seams("x",[2],context_pairs=1,max_context_ratio=20,max_change=.01)["passed"])
    def test_budget_preflight(self):
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            with self.assertRaisesRegex(ValueError,"frame limit exceeded"):q.inspect_clip_seams("x",[5],max_frames=5)
            with self.assertRaises(ValueError):q.inspect_clip_seams("x",[1],max_context_ratio=2)

    def test_authored_cut_limits_share_one_decode(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (0,10,100,110)]
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode:
            r=q.inspect_clip_seams("x",[1,2,3],max_change=.05,boundary_limits={2:.4},include_summary=True)
            self.assertTrue(r["passed"])
            self.assertEqual([row["limit"] for row in r["seams"]],[.05,.4,.05])
            self.assertEqual(r["summary"]["boundary_overrides"],1)
            self.assertEqual(decode.call_count,1)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            for bad in ({4:.5},{True:.5},{2:float("inf")},{2:True}):
                with self.assertRaisesRegex(ValueError,"per-boundary"):
                    q.inspect_clip_seams("x",[2],boundary_limits=bad)

    def test_fused_authored_cuts_share_temporal_decode_and_delivery_gate(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,90,180,190)]
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            baseline=q.inspect_mp4("x",seam_boundaries=[1,2,3],max_seam_change=.05)
            self.assertFalse(baseline["seams"]["passed"])
            self.assertNotIn("limit",baseline["seams"]["measurements"][0])
            r=q.validate_render_delivery("x",width=4,height=4,frames=4,fps=24,seam_boundaries=[1,2,3],max_seam_change=.05,seam_boundary_limits={2:.4},max_flicker_candidates=5)
            self.assertTrue(r["passed"],r["reasons"])
            self.assertEqual([row["limit"] for row in r["inspection"]["seams"]["measurements"]],[.05,.4,.05])
            self.assertEqual(decode.call_count,2)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            for bad in ({4:.5},{True:.5},{2:float("inf")},{2:True}):
                with self.assertRaisesRegex(ValueError,"per-boundary"):
                    q.inspect_mp4("x",seam_boundaries=[2],seam_boundary_limits=bad)
            with self.assertRaisesRegex(ValueError,"per-boundary"):q.inspect_mp4("x",seam_boundary_limits={})

    def test_fused_context_parity_and_gate_single_decode(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,81,95,96,97)]
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            direct=q.inspect_clip_seams("x",[2],context_pairs=1,max_context_ratio=3)
            fused=q.validate_render_delivery("x",width=4,height=4,frames=5,fps=24,seam_boundaries=[2],seam_context_pairs=1,max_seam_context_ratio=3,max_flicker_candidates=5)
            self.assertEqual(direct["seams"],fused["inspection"]["seams"]["measurements"])
            self.assertIn("seam_change",fused["reasons"])
            self.assertEqual(decode.call_count,2)
            self.assertAlmostEqual(direct["seams"][0]["context_ratio"],14.)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            for opts in (dict(seam_context_pairs=9),dict(max_seam_context_ratio=2),dict(seam_context_pairs=1)):
                with self.assertRaises(ValueError):q.inspect_mp4("x",**opts)

    def test_per_boundary_context_limits_fused_and_standalone_parity(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,81,95,96,110,111)]
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            direct=q.inspect_clip_seams("x",[2,4],context_pairs=1,max_context_ratio=3,boundary_context_limits={4:20})
            fused=q.validate_render_delivery("x",width=4,height=4,frames=6,fps=24,seam_boundaries=[2,4],seam_context_pairs=1,max_seam_context_ratio=3,seam_boundary_context_limits={4:20},max_flicker_candidates=6)
            self.assertEqual(direct["seams"],fused["inspection"]["seams"]["measurements"])
            self.assertEqual([r["passed"] for r in direct["seams"]],[False,True])
            self.assertEqual([r["context_limit"] for r in direct["seams"]],[3,20])
            self.assertEqual(decode.call_count,2)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            for limits in ({3:2},{True:2},{2:.5},{2:float("nan")}):
                with self.assertRaisesRegex(ValueError,"per-boundary context"):q.inspect_mp4("x",seam_boundaries=[2],seam_context_pairs=1,seam_boundary_context_limits=limits)

    def test_delivery_derives_seams_from_story_review_and_checks_sample_timeline(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,81,95,96)]
        review={"fps":24,"frames":4,"sample_rate":48000,"total_samples":8000,"windows":[
            {"scene_id":"a","start_frame":0,"end_frame_exclusive":2,"start_sample":0,"end_sample_exclusive":4000},
            {"scene_id":"b","start_frame":2,"end_frame_exclusive":4,"start_sample":4000,"end_sample_exclusive":8000}]}
        opts=dict(width=4,height=4,frames=4,fps=24,max_flicker_candidates=4)
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            out=q.validate_render_delivery("x",scene_review=review,seam_boundary_limits={2:.1},**opts)
            self.assertTrue(out["passed"])
            self.assertEqual([m["frame"] for m in out["inspection"]["seams"]["measurements"]],[2])
            self.assertEqual(decode.call_count,1)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            with self.assertRaisesRegex(ValueError,"disagree"):q.validate_render_delivery("x",scene_review=review,seam_boundaries=[1],**opts)
            with self.assertRaisesRegex(ValueError,"sample timeline"):q.validate_render_delivery("x",scene_review={**review,"total_samples":7999},**opts)
            bad={**review,"windows":[review["windows"][0],{**review["windows"][1],"start_frame":3}]}
            with self.assertRaisesRegex(ValueError,"scene window"):q.validate_render_delivery("x",scene_review=bad,**opts)

    def test_scene_motion_gate_excludes_hard_cut_and_reuses_decode(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,81,180,190)]
        review={"fps":24,"frames":4,"sample_rate":48000,"total_samples":8000,"windows":[
            {"scene_id":"a","start_frame":0,"end_frame_exclusive":2,"start_sample":0,"end_sample_exclusive":4000},
            {"scene_id":"b","start_frame":2,"end_frame_exclusive":4,"start_sample":4000,"end_sample_exclusive":8000}]}
        opts=dict(width=4,height=4,frames=4,fps=24,scene_review=review,max_flicker_candidates=4,max_seam_change=.5)
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            out=q.validate_render_delivery("x",scene_motion_limits={"a":{"min_mean_change":.01},"b":{"max_mean_change":.05}},**opts)
            self.assertEqual(out["reasons"],["scene_motion:a"])
            rows=out["inspection"]["scene_motion"]
            self.assertEqual([r["pairs"] for r in rows],[1,1])
            self.assertAlmostEqual(rows[0]["mean_change"],1/255)
            self.assertAlmostEqual(rows[1]["mean_change"],10/255)
            self.assertEqual(decode.call_count,1)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            with self.assertRaisesRegex(ValueError,"scene motion limits"):q.validate_render_delivery("x",scene_motion_limits={"z":{"min_mean_change":.1}},**opts)

    def test_scene_freeze_fraction_and_run_exclude_boundary(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,80,80,180,190,190)]
        review={"fps":24,"frames":6,"sample_rate":48000,"total_samples":12000,"windows":[
            {"scene_id":"a","start_frame":0,"end_frame_exclusive":3,"start_sample":0,"end_sample_exclusive":6000},
            {"scene_id":"b","start_frame":3,"end_frame_exclusive":6,"start_sample":6000,"end_sample_exclusive":12000}]}
        opts=dict(width=4,height=4,frames=6,fps=24,scene_review=review,max_flicker_candidates=6,max_seam_change=.5)
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            out=q.validate_render_delivery("x",scene_motion_limits={"a":{"max_static_run":1},"b":{"max_static_fraction":.5}},**opts)
            self.assertEqual(out["reasons"],["scene_motion:a"])
            rows=out["inspection"]["scene_motion"]
            self.assertEqual([r["static_fraction"] for r in rows],[1,.5])
            self.assertEqual([r["max_static_run"] for r in rows],[2,1])
            self.assertEqual(decode.call_count,1)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            with self.assertRaisesRegex(ValueError,"scene motion limits"):q.validate_render_delivery("x",scene_motion_limits={"a":{"max_static_run":True}},**opts)

    def test_scene_specific_freeze_thresholds_use_one_decode(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,81,81,180,181,181)]
        review={"fps":24,"frames":6,"sample_rate":48000,"total_samples":12000,"windows":[
            {"scene_id":"a","start_frame":0,"end_frame_exclusive":3,"start_sample":0,"end_sample_exclusive":6000},
            {"scene_id":"b","start_frame":3,"end_frame_exclusive":6,"start_sample":6000,"end_sample_exclusive":12000}]}
        opts=dict(width=4,height=4,frames=6,fps=24,scene_review=review,max_flicker_candidates=6,max_seam_change=.5)
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            out=q.validate_render_delivery("x",scene_motion_limits={"a":{"static_threshold":.005,"max_static_fraction":.5},"b":{"static_threshold":.001,"max_static_fraction":.5}},**opts)
            self.assertEqual(out["reasons"],["scene_motion:a"])
            rows=out["inspection"]["scene_motion"]
            self.assertEqual([r["static_fraction"] for r in rows],[1,.5])
            self.assertEqual([r["static_threshold"] for r in rows],[.005,.001])
            self.assertEqual(decode.call_count,1)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            for thresholds in ([True],[.5,.5],[float("nan")]):
                with self.assertRaisesRegex(ValueError,"scene static thresholds"):
                    q.inspect_mp4("x",scene_motion_windows=[(0,3)],scene_static_thresholds=thresholds)

    def test_scene_peak_motion_limits_exclude_seams(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,80,90,180,180,181)]
        review={"fps":24,"frames":6,"sample_rate":48000,"total_samples":12000,"windows":[
            {"scene_id":"a","start_frame":0,"end_frame_exclusive":3,"start_sample":0,"end_sample_exclusive":6000},
            {"scene_id":"b","start_frame":3,"end_frame_exclusive":6,"start_sample":6000,"end_sample_exclusive":12000}]}
        opts=dict(width=4,height=4,frames=6,fps=24,scene_review=review,max_flicker_candidates=6,max_seam_change=.5)
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            out=q.validate_render_delivery("x",scene_motion_limits={"a":{"min_peak_change":.03,"max_peak_change":.05},"b":{"min_peak_change":.01}},**opts)
            self.assertEqual(out["reasons"],["scene_motion:b"])
            rows=out["inspection"]["scene_motion"]
            self.assertEqual([r["peak_frame"] for r in rows],[2,5])
            self.assertAlmostEqual(rows[0]["peak_change"],10/255)
            self.assertAlmostEqual(rows[1]["peak_change"],1/255)
            self.assertEqual(decode.call_count,1)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            with self.assertRaisesRegex(ValueError,"scene motion limits"):
                q.validate_render_delivery("x",scene_motion_limits={"a":{"min_peak_change":.2,"max_peak_change":.1}},**opts)

    def test_scene_contiguous_active_run_distinguishes_burst_from_isolated_changes(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,90,100,100,100,100,180,190,190,200,200,200)]
        review={"fps":24,"frames":12,"sample_rate":48000,"total_samples":24000,"windows":[
            {"scene_id":"a","start_frame":0,"end_frame_exclusive":6,"start_sample":0,"end_sample_exclusive":12000},
            {"scene_id":"b","start_frame":6,"end_frame_exclusive":12,"start_sample":12000,"end_sample_exclusive":24000}]}
        opts=dict(width=4,height=4,frames=12,fps=24,scene_review=review,max_flicker_candidates=12,max_seam_change=.5)
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            out=q.validate_render_delivery("x",scene_motion_limits={"a":{"min_active_run":2},"b":{"min_active_run":2}},**opts)
            rows=out["inspection"]["scene_motion"]
            self.assertEqual([r["max_active_run"] for r in rows],[2,1])
            self.assertEqual([r["static_fraction"] for r in rows],[.6,.6])
            self.assertAlmostEqual(rows[0]["mean_change"],rows[1]["mean_change"])
            self.assertEqual(out["reasons"],["scene_motion:b"])
            self.assertEqual(decode.call_count,1)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            for bad in (-1,True,1.5):
                with self.assertRaisesRegex(ValueError,"scene motion limits"):q.validate_render_delivery("x",scene_motion_limits={"a":{"min_active_run":bad}},**opts)

    def test_scene_active_run_upper_limit_and_repair_location(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,90,100,100,100,110,180,180,180,190,200,210)]
        review={"fps":24,"frames":12,"sample_rate":48000,"total_samples":24000,"windows":[{"scene_id":"a","start_frame":0,"end_frame_exclusive":6,"start_sample":0,"end_sample_exclusive":12000},{"scene_id":"b","start_frame":6,"end_frame_exclusive":12,"start_sample":12000,"end_sample_exclusive":24000}]}
        opts=dict(width=4,height=4,frames=12,fps=24,scene_review=review,max_flicker_candidates=12,max_seam_change=.5)
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            out=q.validate_render_delivery("x",scene_motion_limits={"a":{"min_active_run":2,"max_active_run":2},"b":{"max_active_run":2}},**opts)
            self.assertEqual(out["reasons"],["scene_motion:b"])
            rows=out["inspection"]["scene_motion"]
            self.assertEqual([(r["max_active_run"],r["max_active_run_start_frame"],r["max_static_run"],r["max_static_run_start_frame"]) for r in rows],[(2,1,2,3),(3,9,2,7)])
            self.assertEqual(decode.call_count,1)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            with self.assertRaisesRegex(ValueError,"scene motion limits"):q.validate_render_delivery("x",scene_motion_limits={"a":{"min_active_run":3,"max_active_run":2}},**opts)

    def test_authored_action_windows_exclude_window_entry_and_report_repair_range(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,90,100,100,100,110,180,180,180,190,200,210)]
        review={"fps":24,"frames":12,"sample_rate":48000,"total_samples":24000,"windows":[{"scene_id":"a","start_frame":0,"end_frame_exclusive":6,"start_sample":0,"end_sample_exclusive":12000},{"scene_id":"b","start_frame":6,"end_frame_exclusive":12,"start_sample":12000,"end_sample_exclusive":24000}]}
        opts=dict(width=4,height=4,frames=12,fps=24,scene_review=review,max_flicker_candidates=12,max_seam_change=.5)
        action={"start_frame":0,"end_frame_exclusive":3,"min_active_pairs":2}
        hold={"start_frame":3,"end_frame_exclusive":6,"max_active_pairs":0}
        limits={"a":{"action_windows":[action,hold]},"b":{"action_windows":[{"start_frame":0,"end_frame_exclusive":3,"max_active_pairs":0},{"start_frame":3,"end_frame_exclusive":6,"min_active_pairs":2}]}}
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            result=q.validate_render_delivery("x",scene_motion_limits=limits,**opts)
            self.assertEqual(result["reasons"],["scene_action_window:a:3"])
            rows=result["inspection"]["scene_motion"]
            self.assertEqual([(w["start_frame"],w["active_pairs"],w["passed"]) for r in rows for w in r["action_windows"]],[(0,2,True),(3,1,False),(6,0,True),(9,2,True)])
            self.assertEqual(decode.call_count,1)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            for bad in ([action,action],[{**action,"min_active_pairs":3}],[{**action,"end_frame_exclusive":7}]):
                with self.assertRaisesRegex(ValueError,"scene action"):q.validate_render_delivery("x",scene_motion_limits={"a":{"action_windows":bad}},**opts)


    def test_window_static_run_detects_freeze_despite_equal_active_count(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,90,100,100,100,110,180,190,190,200,200,210)]
        review={"fps":24,"frames":12,"sample_rate":48000,"total_samples":24000,"windows":[{"scene_id":"a","start_frame":0,"end_frame_exclusive":6,"start_sample":0,"end_sample_exclusive":12000},{"scene_id":"b","start_frame":6,"end_frame_exclusive":12,"start_sample":12000,"end_sample_exclusive":24000}]}
        opts=dict(width=4,height=4,frames=12,fps=24,scene_review=review,max_flicker_candidates=12,max_seam_change=.5)
        policy={"start_frame":0,"end_frame_exclusive":6,"min_active_pairs":3,"max_static_run":1}
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            out=q.validate_render_delivery("x",scene_motion_limits={sid:{"action_windows":[policy]} for sid in ("a","b")},**opts)
            self.assertEqual(out["reasons"],["scene_action_window:a:0"])
            rows=[r["action_windows"][0] for r in out["inspection"]["scene_motion"]]
            self.assertEqual([(r["active_pairs"],r["max_static_run"],r["max_static_run_start_frame"],r["passed"]) for r in rows],[(3,2,3,False),(3,1,8,True)])
            self.assertEqual(decode.call_count,1)
        with patch.object(q,"_metadata",side_effect=AssertionError("unneeded probe")):
            for bad in (True,-1,6):
                with self.assertRaisesRegex(ValueError,"static run limit"):
                    q.validate_render_delivery("x",scene_motion_limits={"a":{"action_windows":[{**policy,"max_static_run":bad}]}},**opts)

    def test_action_repair_windows_are_structured_and_include_all_failure_causes(self):
        imgs=[Image.new("RGB",(4,4),(i,i,i)) for i in (80,90,90,90,100,100,180,190,200,200,210,220)]
        review={"fps":24,"frames":12,"sample_rate":48000,"total_samples":24000,"windows":[{"scene_id":"a","start_frame":0,"end_frame_exclusive":6,"start_sample":0,"end_sample_exclusive":12000},{"scene_id":"b","start_frame":6,"end_frame_exclusive":12,"start_sample":12000,"end_sample_exclusive":24000}]}
        opts=dict(width=4,height=4,frames=12,fps=24,scene_review=review,max_flicker_candidates=12,max_seam_change=.5)
        policy={"a":{"action_windows":[{"start_frame":0,"end_frame_exclusive":6,"min_active_pairs":3,"max_static_run":1}]},"b":{"action_windows":[{"start_frame":0,"end_frame_exclusive":6,"max_active_pairs":5}]}}
        with patch.object(q,"_metadata",return_value=(Path("x"),4,4,"h264")),patch.object(q,"_decode_rgb",side_effect=lambda *a:(f for f in imgs)) as decode,patch.object(q,"inspect_frame_timing",return_value={"passed":True}):
            out=q.validate_render_delivery("x",scene_motion_limits=policy,**opts)
            self.assertEqual(out["action_repair_windows"],[{"scene_id":"a","start_frame":0,"end_frame_exclusive":6,"causes":["insufficient_motion","static_run"]}])
            self.assertEqual(decode.call_count,1)
            ok=q.validate_render_delivery("x",scene_motion_limits={"b":policy["b"]},**opts)
            self.assertEqual(ok["action_repair_windows"],[])

    @unittest.skipUnless(__import__("shutil").which("ffmpeg") and __import__("shutil").which("ffprobe"),"FFmpeg required")
    def test_assemble_validated_jobs_remux_once_and_reject_bad_output(self):
        import tempfile,subprocess
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);clips=[]
            for i,color in enumerate(("red","blue")):
                p=root/f"part{i}.mp4"
                subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",f"color={color}:s=64x64:r=24","-frames:v","3","-c:v","libx264","-threads","2","-pix_fmt","yuv420p",str(p)],check=True)
                clips.append({"path":p,"frames":3})
            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                out=q.assemble_verified_video_jobs(clips,root/"joined.mp4",width=64,height=64,fps=24,delivery_options={"max_dark_fraction":1,"max_flicker_candidates":6})
                self.assertTrue(out["published"]);self.assertEqual(out["frames"],6)
                self.assertFalse(out["video_reencoded"]);self.assertEqual(decode.call_count,1)
            self.assertTrue((root/"joined.mp4").is_file())
            with self.assertRaises(FileExistsError):
                q.assemble_verified_video_jobs(clips,root/"joined.mp4",width=64,height=64,fps=24)
            reject=q.assemble_verified_video_jobs(clips,root/"reject.mp4",width=64,height=64,fps=24,delivery_options={"seam_boundaries":[3],"max_seam_change":0})
            self.assertFalse(reject["published"]);self.assertIn("seam_change",reject["delivery"]["reasons"])
            self.assertFalse((root/"reject.mp4").exists())
            with self.assertRaisesRegex(ValueError,"stream mismatch"):
                q.assemble_verified_video_jobs([{**clips[0],"frames":4},clips[1]],root/"wrong.mp4",width=64,height=64,fps=24)

    def test_assembly_staging_copy_fallback_and_budget(self):
        import tempfile,errno
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/"original";source.write_bytes(b"video")
            with patch("os.link",side_effect=OSError(errno.EXDEV,"cross device")):
                self.assertEqual(q._stage_assembly_job(source,root/"copy",5),5)
                self.assertEqual((root/"copy").read_bytes(),b"video")
                with self.assertRaisesRegex(ValueError,"copy budget"):
                    q._stage_assembly_job(source,root/"too-small",4)
                self.assertFalse((root/"too-small").exists())
            self.assertEqual(q._stage_assembly_job(source,root/"linked",0),0)
            self.assertEqual((root/"linked").read_bytes(),source.read_bytes())
