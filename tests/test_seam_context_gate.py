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
