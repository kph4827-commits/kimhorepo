import unittest,math
from unittest.mock import patch
from PIL import Image
from video_engine.decoded_quality import region_motion_report,rgb_difference
class SingleRegionBuffer(unittest.TestCase):
    def test_precomputed_region_and_gate(self):
        a=Image.new("RGB",(8,8));b=a.copy();b.paste("white",(0,0,4,8))
        with patch("math.floor",wraps=math.floor) as floor,patch("math.ceil",wraps=math.ceil) as ceil,patch("video_engine.decoded_quality.rgb_difference",wraps=rgb_difference) as diff:
            r=region_motion_report([a,b,b],(0,0,.5,1),min_active_fraction=.6)
            self.assertEqual((floor.call_count,ceil.call_count),(2,2))
            self.assertIsNotNone(diff.call_args_list[1].kwargs["out"])
        self.assertEqual(r["active_fraction"],.5);self.assertFalse(r["active_fraction_passed"])
        self.assertTrue(region_motion_report([a,b,b],(0,0,.5,1),min_active_fraction=.5)["active_fraction_passed"])
