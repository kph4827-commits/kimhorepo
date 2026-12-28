import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import inspect_mp4
class HoldDiagnostics(unittest.TestCase):
    def test_intentional_hold_and_violation(self):
        frames=[Image.new("RGB",(16,16),(v,v,v)) for v in (30,30,30,100)]
        with patch("video_engine.decoded_quality._metadata",return_value=("x",16,16,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *_:(f for f in frames)):
            self.assertTrue(inspect_mp4("x",hold_ranges=[[0,3]])["holds"]["passed"])
            self.assertFalse(inspect_mp4("x",hold_ranges=[[1,4]])["holds"]["passed"])
    def test_missing(self):
        from video_engine.decoded_quality import HoldDifferenceAccumulator
        h=HoldDifferenceAccumulator([[0,2]]);h.add(None)
        with self.assertRaises(ValueError):h.report()
