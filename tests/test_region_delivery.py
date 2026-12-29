import unittest
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import validate_render_delivery
class RegionDeliveryTests(unittest.TestCase):
    def test_one_decode_static_region_rejection(self):
        a=Image.new("RGB",(16,16),(80,80,80));b=a.copy();b.paste((120,120,120),(8,0,16,16))
        regions={"left":(0,0,.5,1),"right":(.5,0,1,1)}
        kw=dict(width=16,height=16,frames=3,fps=24,regions=regions,max_flicker_candidates=3)
        with patch("video_engine.decoded_quality._metadata",return_value=("x",16,16,"h264")),patch("video_engine.decoded_quality._decode_rgb",side_effect=lambda *_:(f for f in (a,b,a))) as decode,patch("video_engine.decoded_quality.inspect_frame_timing",return_value={"passed":True}):
            result=validate_render_delivery("x",**kw,min_region_active_fraction={"left":.5,"right":1.})
            self.assertEqual(result["reasons"],["region_motion:left"])
            self.assertEqual(decode.call_count,1)
            self.assertEqual(result["inspection"]["regions"]["right"]["active_fraction"],1.)
            self.assertTrue(validate_render_delivery("x",**kw,min_region_active_fraction={"right":1.})["passed"])
    def test_bad_region_limits_rejected_before_decode(self):
        kw=dict(width=16,height=16,frames=3,fps=24,regions={"r":(0,0,1,1)})
        with patch("video_engine.decoded_quality.inspect_mp4",side_effect=AssertionError("decoded invalid request")):
            for limits in ({"missing":.5},{"r":True},{"r":float("nan")},{"r":1.01},[]):
                with self.subTest(limits=limits),self.assertRaisesRegex(ValueError,"region active fraction"):
                    validate_render_delivery("x",**kw,min_region_active_fraction=limits)
