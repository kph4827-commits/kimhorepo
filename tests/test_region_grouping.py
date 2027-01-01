import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from video_engine.decoded_quality import RegionDifferenceAccumulator,multi_region_motion_report,rgb_difference
class RegionGrouping(unittest.TestCase):
    def test_shared_pixel_regions(self):
        class Counted(np.ndarray):
            calls=0
            def mean(self,*a,**kw):
                Counted.calls+=1;return super().mean(*a,**kw)
        regions={"a":(0,0,1,1),"b":(.01,0,1,1)}
        acc=RegionDifferenceAccumulator(regions);acc.add(None,(8,8))
        d=np.ones((8,8,3),dtype=np.int16).view(Counted);acc.add(d,(8,8))
        self.assertEqual(Counted.calls,1);self.assertEqual(acc.report()["a"],acc.report()["b"])
    def test_gate_and_buffer(self):
        a=Image.new("RGB",(8,8));b=Image.new("RGB",(8,8),"white")
        with patch("video_engine.decoded_quality.rgb_difference",wraps=rgb_difference) as diff:
            r=multi_region_motion_report([a,b,b],{"a":(0,0,1,1)},min_active_fraction={"a":.6})
            self.assertIsNone(diff.call_args_list[0].kwargs["out"]);self.assertIsNotNone(diff.call_args_list[1].kwargs["out"])
        self.assertEqual(r["a"]["active_fraction"],.5);self.assertFalse(r["a"]["active_fraction_passed"])
        with self.assertRaises(ValueError):multi_region_motion_report([a,b],{"a":(0,0,1,1)},min_active_fraction={"unknown":.5})
