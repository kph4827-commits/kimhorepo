import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import inspect_mp4,multi_region_motion_report
from video_engine.temporal_quality import luminance_diagnostics
class FusedInspectionTests(unittest.TestCase):
    def test_equivalent_and_one_decode(self):
        a=Image.new("RGB",(16,16),"black");b=a.copy();b.paste("white",(8,0,16,16))
        frames=[a,b,a];regions={"left":(0,0,.5,1),"right":(.5,0,1,1)}
        with patch("video_engine.decoded_quality._metadata",return_value=("x",16,16,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *_:(f for f in frames)) as decode:
            r=inspect_mp4("x",luminance=True,regions=regions)
            self.assertEqual(decode.call_count,1)
        self.assertEqual(r["luminance"],luminance_diagnostics(frames))
        self.assertEqual(r["regions"],multi_region_motion_report(frames,regions))
