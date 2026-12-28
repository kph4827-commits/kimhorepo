import unittest
from PIL import Image
from video_engine.decoded_quality import multi_region_motion_report,region_motion_report
class MultiRegionTests(unittest.TestCase):
    def test_equivalence(self):
        a=Image.new("RGB",(16,16),"black");b=a.copy();b.paste("white",(8,0,16,16))
        regions={"a":(0,0,.5,1),"b":(.5,0,1,1)}
        result=multi_region_motion_report(iter([a,b]),regions)
        for name,r in regions.items():self.assertEqual(result[name],region_motion_report([a,b],r))
    def test_invalid(self):
        with self.assertRaises(ValueError):multi_region_motion_report([], {})
