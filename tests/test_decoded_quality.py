import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from video_engine.temporal_quality import TemporalAccumulator,temporal_report
from video_engine.camera_movie import export_camera_movie
from video_engine.camera_track import CameraKey,CameraTrack
from video_engine.decoded_quality import inspect_mp4
from video_engine.encode import encode_mp4

class DecodedQualityTests(unittest.TestCase):
    def test_accumulator_equivalent(self):
        images=[Image.new("RGB",(8,8),(v,v,v)) for v in (0,0,5,255,255)]
        a=TemporalAccumulator()
        for im in images:a.add(im)
        self.assertEqual(a.report(),temporal_report(images))
    def test_inspection_is_one_pass(self):
        calls=[]
        def source(i,t):
            calls.append(i);return Image.new("RGB",(32,32),(i*12,0,0))
        track=CameraTrack([CameraKey(0)])
        with patch("video_engine.camera_movie.encode_mp4",side_effect=lambda frames,*a:len(list(frames))):
            r=export_camera_movie(source,track,"unused",width=32,height=32,fps=5,duration=1,inspect=True)
        self.assertEqual(calls,list(range(5)))
        self.assertEqual(r.quality["frames"],5)
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_encoded_video(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.mp4"
            encode_mp4([bytes([0,0,0,255])*256]*2+[bytes([255,255,255,255])*256]*2,p,16,16,4)
            r=inspect_mp4(p)
            self.assertEqual(r["quality"]["frames"],4)
            self.assertEqual(r["codec"],"h264")
            self.assertEqual(r["quality"]["candidate_cuts"],1)
            with self.assertRaises(ValueError):inspect_mp4(p,max_pixels=50)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_actual_static_span_single_decode_and_delivery(self):
        from video_engine import decoded_quality as q
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"freeze.mp4"
            frames=[bytes([v,v,v,255])*256 for v in (64,64,64,128,128,120)]
            encode_mp4(frames,p,16,16,4)
            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                r=q.validate_render_delivery(p,width=16,height=16,frames=6,fps=4,max_longest_static_pairs=1,include_static_span=True)
            self.assertEqual(decode.call_count,1)
            self.assertEqual(r["inspection"]["quality"]["longest_static_span"],(0,2))
            self.assertIn("static_run",r["reasons"])
            self.assertNotIn("longest_static_span",q.inspect_mp4(p)["quality"])
            with self.assertRaisesRegex(ValueError,"static span"):q.inspect_mp4(p,include_static_span=1)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_multiple_static_spans_one_decode(self):
        from video_engine import decoded_quality as q
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"multi.mp4"
            values=(64,64,128,128,90,90,90,120)
            encode_mp4([bytes([x,x,x,255])*256 for x in values],p,16,16,4)
            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                r=q.validate_render_delivery(p,width=16,height=16,frames=len(values),fps=4,static_span_limit=4,max_longest_static_pairs=1)
            self.assertEqual(decode.call_count,1)
            self.assertEqual(r["inspection"]["quality"]["static_spans"],[(0,1),(2,3),(4,6)])
            self.assertFalse(r["inspection"]["quality"]["static_spans_truncated"])
            self.assertIn("static_run",r["reasons"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_localize_all_failed_action_static_runs_and_truncation(self):
        from video_engine import decoded_quality as q
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"localized.mp4"
            values=(64,64,64,80,90,100,110,120,120,120,140,150)
            encode_mp4([bytes([x,x,x,255])*256 for x in values],p,16,16,4)
            review={"fps":4,"frames":12,"sample_rate":8000,"total_samples":24000,"windows":[{"scene_id":"a","start_frame":0,"end_frame_exclusive":12,"start_sample":0,"end_sample_exclusive":24000}]}
            limits={"a":{"action_windows":[{"start_frame":0,"end_frame_exclusive":12,"max_static_run":1}]}}
            opts=dict(width=16,height=16,frames=12,fps=4,scene_review=review,scene_motion_limits=limits)
            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                r=q.validate_render_delivery(p,action_static_span_limit=4,**opts)
            self.assertEqual(decode.call_count,1)
            self.assertEqual(r["reasons"],["scene_action_window:a:0"])
            self.assertEqual(r["action_repair_windows"],[{"scene_id":"a","start_frame":0,"end_frame_exclusive":12,"causes":["static_run"]}])
            self.assertEqual(r["localized_action_repair_windows"],[{"scene_id":"a","source_start_frame":0,"source_end_frame_exclusive":12,"spans":[[0,3],[7,10]]}])
            short=q.validate_render_delivery(p,action_static_span_limit=1,**opts)
            self.assertEqual(short["localized_action_repair_windows"],[])
            self.assertTrue(short["inspection"]["scene_motion"][0]["action_windows"][0]["static_repair_spans_truncated"])

            # Two failed static runs have four candidate pairs. A deficit of
            # two can be repaired locally; a larger deficit cannot.
            mixed={"a":{"action_windows":[{"start_frame":0,"end_frame_exclusive":12,"max_static_run":1,"min_active_pairs":9}]}}
            both=q.validate_render_delivery(p,action_static_span_limit=4,**{**opts,"scene_motion_limits":mixed})
            self.assertEqual(both["action_repair_windows"][0]["causes"],["insufficient_motion","static_run"])
            self.assertEqual(both["localized_action_repair_windows"],r["localized_action_repair_windows"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_long_job_assembly_is_opt_in_and_bounded(self):
        from video_engine.decoded_quality import assemble_verified_video_jobs
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/"long.mp4";target=root/"out.mp4"
            encode_mp4([bytes([80+i,100,120,255])*256 for i in range(28)],source,16,16,24)
            clips=[{"path":source,"frames":28}]
            opts=dict(width=16,height=16,fps=24,delivery_options={"max_flicker_candidates":28})
            with self.assertRaisesRegex(ValueError,"assembly job"):
                assemble_verified_video_jobs(clips,target,**opts)
            self.assertFalse(target.exists())
            with patch("video_engine.decoded_quality.subprocess.check_output",side_effect=AssertionError("unexpected probe")):
                with self.assertRaisesRegex(ValueError,"timeline frame limit"):
                    assemble_verified_video_jobs([{"path":"missing","frames":96}]*9,target,max_job_frames=96,**opts)
            result=assemble_verified_video_jobs(clips,target,max_job_frames=48,**opts)
            self.assertTrue(result["published"])
            self.assertEqual((result["frames"],result["jobs"],result["video_reencoded"]),(28,1,False))
            self.assertEqual(result["delivery"]["inspection"]["quality"]["frames"],28)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_highlight_gate_detects_near_white_pixels_in_one_decode(self):
        from video_engine import decoded_quality as q
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"highlights.mp4"
            frames=[bytes([90,90,90,255])*256,bytes([255,255,255,255])*128+bytes([80,80,80,255])*128,bytes([100,100,100,255])*256]
            encode_mp4(frames,p,16,16,24)
            opts=dict(width=16,height=16,frames=3,fps=24,max_flicker_candidates=3)
            legacy=q.validate_render_delivery(p,**opts)
            self.assertTrue(legacy["passed"])
            self.assertNotIn("peak_highlight_fraction",legacy["inspection"]["luminance"])
            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                strict=q.validate_render_delivery(p,max_highlight_fraction=.4,**opts)
            self.assertEqual(decode.call_count,1)
            self.assertEqual(strict["reasons"],["overexposed_frame"])
            self.assertEqual(strict["inspection"]["luminance"]["peak_highlight_frame"],1)
            self.assertAlmostEqual(strict["inspection"]["luminance"]["peak_highlight_fraction"],.5,places=1)
            self.assertTrue(q.validate_render_delivery(p,max_highlight_fraction=.6,**opts)["passed"])
            with self.assertRaisesRegex(ValueError,"highlight fraction"):
                q.validate_render_delivery(p,max_highlight_fraction=True,**opts)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_persistent_highlight_budget_preserves_intentional_single_flash(self):
        from video_engine import decoded_quality as q
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"flash.mp4"
            opts=dict(width=16,height=16,frames=6,fps=24,max_flicker_candidates=6,max_highlight_fraction=.4)
            for values,expected in (((90,255,90,90,255,90),1),((90,255,255,90,90,90),2)):
                encode_mp4([bytes([v,v,v,255])*256 for v in values],p,16,16,24)
                with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                    r=q.validate_render_delivery(p,max_highlight_run_frames=1,**opts)
                self.assertEqual(decode.call_count,1)
                self.assertEqual(r["inspection"]["luminance"]["longest_highlight_run"],expected)
                self.assertEqual(r["passed"],expected==1)
                self.assertIn("overexposed_frame",q.validate_render_delivery(p,**opts)["reasons"])
            with self.assertRaisesRegex(ValueError,"highlight run"):
                q.validate_render_delivery(p,max_highlight_run_frames=True,**opts)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_highlight_total_budget_and_longest_span_one_decode(self):
        from video_engine import decoded_quality as q
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"flash.mp4"
            values=(90,255,90,90,255,90)
            encode_mp4([bytes([v,v,v,255])*256 for v in values],p,16,16,24)
            opts=dict(width=16,height=16,frames=6,fps=24,max_flicker_candidates=6,max_highlight_fraction=.4,max_highlight_run_frames=1)
            with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                result=q.validate_render_delivery(p,max_highlight_total_frames=1,**opts)
            self.assertEqual(decode.call_count,1)
            self.assertEqual(result["reasons"],["overexposed_total"])
            self.assertEqual(result["inspection"]["luminance"]["longest_highlight_span"],(1,2))
            self.assertEqual(result["inspection"]["luminance"]["highlight_frames"],2)
            self.assertTrue(q.validate_render_delivery(p,max_highlight_total_frames=2,**opts)["passed"])
            for limit in (True,-1,7):
                with self.assertRaisesRegex(ValueError,"highlight total"):q.validate_render_delivery(p,max_highlight_total_frames=limit,**opts)
            with self.assertRaisesRegex(ValueError,"highlight total"):
                q.validate_render_delivery(p,width=16,height=16,frames=6,fps=24,max_highlight_total_frames=1)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_dark_run_gate_localizes_contiguous_blackout_one_decode(self):
        from video_engine import decoded_quality as q
        with tempfile.TemporaryDirectory() as d:
            opts=dict(width=16,height=16,frames=6,fps=24,max_flicker_candidates=6,max_dark_fraction=.5)
            for name,values,expected,span in (("separate",(90,0,90,90,0,90),1,(1,2)),("consecutive",(90,0,0,90,90,90),2,(1,3))):
                p=Path(d)/(name+".mp4")
                encode_mp4([bytes([v,v,v,255])*256 for v in values],p,16,16,24)
                legacy=q.validate_render_delivery(p,**opts)
                self.assertTrue(legacy["passed"]);self.assertNotIn("longest_dark_span",legacy["inspection"]["luminance"])
                with patch.object(q,"_decode_rgb",wraps=q._decode_rgb) as decode:
                    r=q.validate_render_delivery(p,max_dark_run_frames=1,**opts)
                self.assertEqual(decode.call_count,1)
                self.assertEqual(r["reasons"],[] if expected==1 else ["dark_run"])
                self.assertEqual(r["inspection"]["luminance"]["longest_dark_span"],span)
                self.assertEqual(r["inspection"]["luminance"]["dark_frames"],2)
            for bad in (True,-1,7):
                with self.assertRaisesRegex(ValueError,"dark run"):q.validate_render_delivery("missing.mp4",max_dark_run_frames=bad,**opts)
