import unittest
from PIL import Image
from video_engine.decoded_quality import region_motion_report
class RegionTests(unittest.TestCase):
    def test_localized_change(self):
        a=Image.new("RGB",(16,16),"black");b=a.copy();b.paste("white",(8,0,16,16))
        self.assertEqual(region_motion_report([a,b],(0,0,.5,1))["active_pairs"],0)
        self.assertEqual(region_motion_report([a,b],(.5,0,1,1))["mean_change"],1)
    def test_invalid_region(self):
        with self.assertRaises(ValueError):region_motion_report([], (1,0,0,1))
