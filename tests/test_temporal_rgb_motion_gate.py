import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.temporal_quality import temporal_report,temporal_gate,luminance_diagnostics
class TemporalRGBGate(unittest.TestCase):
    def test_rgb_copy_elimination_and_motion_gate(self):
        frames=[Image.new("RGB",(8,8),(v,v,v)) for v in [0,30,60]]
        with patch.object(Image.Image,"convert",side_effect=AssertionError("unneeded RGB copy")):
            r=temporal_report(frames);l=luminance_diagnostics(frames)
        self.assertEqual(l["frames"],3);self.assertAlmostEqual(r["mean_noncut_change"],30/255)
        self.assertTrue(temporal_gate(r,max_mean_noncut_change=.12)["passed"])
        self.assertIn("high_mean_noncut_motion",temporal_gate(r,max_mean_noncut_change=.1)["reasons"])
        self.assertEqual(temporal_report([f.convert("RGBA") for f in frames]),r)
