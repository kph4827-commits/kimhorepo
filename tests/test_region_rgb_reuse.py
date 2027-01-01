import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import multi_region_motion_report,region_motion_report
class RGBRegionReuse(unittest.TestCase):
    def test_rgb_skips_conversion_rgba_preserves_results(self):
        a=Image.new("RGB",(8,8),"black");b=Image.new("RGB",(8,8),"white")
        r=(0,0,1,1)
        expected=region_motion_report([a,b],r)
        rgba=[a.convert("RGBA"),b.convert("RGBA")]
        with patch.object(Image.Image,"convert",side_effect=AssertionError("unneeded RGB copy")):
            self.assertEqual(region_motion_report([a,b],r),expected)
            self.assertEqual(multi_region_motion_report([a,b],{"all":r})["all"],expected)
        self.assertEqual(multi_region_motion_report(rgba,{"all":r})["all"],expected)
