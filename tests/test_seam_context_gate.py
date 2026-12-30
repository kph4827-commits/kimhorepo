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
